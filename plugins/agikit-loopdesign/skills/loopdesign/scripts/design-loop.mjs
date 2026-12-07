/**
 * State machine deterministik loopdesign (AGIKIT).
 *
 * Siklus: DRAFT -> MEASURE -> GATE -> CRITIC -> PATCH -> DONE | HALT
 *
 * Menghubungkan jalur produksi:
 *   - measureAndGateWithBehavior() (./design-behavior.mjs)
 *   - collectDomSummary() & comparePairwise() (./design-pairwise.mjs)
 *   - criticInput() & nextLoopAction() (./design-gate.mjs)
 *   - recordLoopIteration() & stuckVerdict() (./design-behavior.mjs)
 *   - defaultDoneGate() (pure JS, atau deps.doneGateFn opsional)
 *
 * Syarat terminasi DONE: Design-Gate PASS + Behavior Probe PASS + Done-Gate PASS.
 * State loop disimpan di <workspace>/.tmp/loopdesign/ (nol /tmp).
 */
import { existsSync, readFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { criticInput, nextLoopAction } from "./design-gate.mjs";
import { measureAndGateWithBehavior, recordLoopIteration, stuckVerdict } from "./design-behavior.mjs";
import { parseDesignFile } from "./design-measure.mjs";
import { collectDomSummary, comparePairwise } from "./design-pairwise.mjs";

export const LOOP_STATES = Object.freeze(["DRAFT", "MEASURE", "GATE", "CRITIC", "PATCH", "DONE", "HALT"]);
export const CRITIC_AGENT = "agikit-design-critic";
export const USAGE = "usage: node design-loop.mjs --target <url|file> [--design DESIGN.md] [--iteration 1] [--max-iterations 8] [--workspace .] [--prev-target <url|file>] [--prev-findings N] [--consecutive-failures N] [--critic-scores '<json>']";

export function defaultStateDir(workspace = ".") {
  return resolve(workspace, ".tmp", "loopdesign");
}

export function defaultDoneGate({ gatePass = false } = {}) {
  return { isDone: gatePass === true };
}

async function runDoneGate({ gatePass, doneGateInput }, doneGateFn) {
  if (typeof doneGateFn === "function") return doneGateFn(doneGateInput);
  return defaultDoneGate({ gatePass, doneGateInput });
}

function hasBehaviorFailure(findings = []) {
  return findings.some((f) => (f.check === "behavior" || f.check === "probe-gagal") && f.severity === "fail");
}

/**
 * Jalankan satu iterasi state machine loopdesign (MEASURE -> GATE -> DONE | HALT | CRITIC -> PATCH).
 */
export async function stepDesignLoop(ctx = {}, deps = {}) {
  const {
    target,
    prevTarget = null,
    iteration = 1,
    maxIterations = 8,
    consecutiveFailures = 0,
    prevFindingsCount = null,
    workspace = ".",
    stateDir = defaultStateDir(workspace),
    brief = null,
    design = null,
    golden = null,
    mwg = undefined,
    behaviorContract = undefined,
    prevContract = undefined,
    designFile = undefined,
    measureOpts = {},
    doneGateInput = null,
  } = ctx;

  const measureFn = deps.measureFn ?? measureAndGateWithBehavior;
  const domFn = deps.domFn ?? collectDomSummary;
  const pairwiseFn = deps.pairwiseFn ?? comparePairwise;
  const criticBuilder = deps.criticBuilder ?? criticInput;
  const criticRunner = deps.criticRunner ?? null;
  const patchRunner = deps.patchRunner ?? null;
  const doneGateFn = deps.doneGateFn ?? null;

  const transitions = [];
  if (iteration === 1) transitions.push("DRAFT->MEASURE");

  // MEASURE
  const gate = await measureFn(target, {
    ...measureOpts,
    outDir: measureOpts.outDir ?? stateDir,
    behaviorContract,
    designFile,
  });
  const dom = await domFn(target);
  const pairwise = prevTarget
    ? await pairwiseFn(prevTarget, target, {
      nameA: `iter-${Math.max(1, iteration - 1)}`,
      nameB: `iter-${iteration}`,
      contractA: prevContract,
      contractB: behaviorContract,
    })
    : null;

  transitions.push("MEASURE->GATE");

  // GATE
  const findings = Array.isArray(gate?.findings) ? gate.findings : [];
  const failCount = findings.filter((f) => f.severity === "fail").length;
  const behaviorProbePassed = !hasBehaviorFailure(findings);
  const gatePass = !!gate?.pass && behaviorProbePassed;

  recordLoopIteration(stateDir, { iteration, findings: failCount, pass: gatePass, mwg });
  const stuck = stuckVerdict(stateDir);
  const improved = prevFindingsCount === null ? true : gatePass || failCount < prevFindingsCount;
  const nextConsecutiveFailures = gatePass ? 0 : consecutiveFailures + 1;

  const next = nextLoopAction({
    iteration,
    maxIterations,
    gatePass,
    improved,
    consecutiveFailures: nextConsecutiveFailures,
    stuck,
  });

  if (next.action === "done") {
    const doneGate = await runDoneGate({ gatePass, doneGateInput }, doneGateFn);
    if (doneGate?.isDone) {
      transitions.push("GATE->DONE");
      return {
        state: "DONE",
        iteration,
        reason: "design-gate-behavior-dan-done-gate-lolos",
        verdict: null,
        failCount,
        gate,
        behaviorProbePassed,
        doneGate,
        dom,
        pairwise,
        criticPacket: null,
        criticResult: null,
        patchResult: null,
        criticAgent: CRITIC_AGENT,
        stateDir,
        transitions,
      };
    }
    transitions.push("GATE->HALT");
    return {
      state: "HALT",
      iteration,
      reason: "done-gate-gagal",
      verdict: doneGate?.failureReason ?? "Done-Gate gagal",
      failCount,
      gate,
      behaviorProbePassed,
      doneGate,
      dom,
      pairwise,
      criticPacket: null,
      criticResult: null,
      patchResult: null,
      criticAgent: CRITIC_AGENT,
      stateDir,
      transitions,
    };
  }

  if (next.action === "stop") {
    transitions.push("GATE->HALT");
    return {
      state: "HALT",
      iteration,
      reason: next.reason,
      verdict: next.verdict ?? null,
      failCount,
      gate,
      behaviorProbePassed,
      doneGate: null,
      dom,
      pairwise,
      criticPacket: null,
      criticResult: null,
      patchResult: null,
      criticAgent: CRITIC_AGENT,
      stateDir,
      transitions,
    };
  }

  // CRITIC (kirim paket bersih hasil criticInput(), tanpa kode/klaim Maker)
  transitions.push("GATE->CRITIC");
  const safeBrief = brief && typeof brief === "object" && !Array.isArray(brief)
    ? Object.fromEntries(Object.entries(brief).filter(([k]) => !/^(code|source|claims|prompt)$/i.test(k)))
    : brief;
  const criticPacket = criticBuilder({
    screenshots: gate?.screenshots ?? [],
    gate,
    brief: safeBrief,
    behavior: gate?.behavior ?? null,
    golden,
    design,
  });
  const criticResult = criticRunner
    ? await criticRunner(criticPacket, { agent: CRITIC_AGENT, pairwise, dom, iteration })
    : null;

  let patchResult = null;
  let state = "CRITIC";
  if (patchRunner) {
    transitions.push("CRITIC->PATCH");
    patchResult = await patchRunner({
      target,
      iteration,
      gate,
      criticPacket,
      criticResult,
      pairwise,
    });
    state = "PATCH";
  }

  return {
    state,
    iteration,
    reason: next.reason,
    verdict: null,
    failCount,
    consecutiveFailures: nextConsecutiveFailures,
    gate,
    behaviorProbePassed,
    doneGate: null,
    dom,
    pairwise,
    criticPacket,
    criticResult,
    patchResult,
    criticAgent: CRITIC_AGENT,
    stateDir,
    transitions,
  };
}

/**
 * Jalankan loop penuh DRAFT -> (MEASURE -> GATE -> CRITIC -> PATCH)* -> DONE | HALT.
 */
export async function runDesignLoop(initialCtx = {}, deps = {}) {
  const maxIterations = initialCtx.maxIterations ?? 8;
  let curTarget = initialCtx.target;
  let prevTarget = null;
  let prevFindingsCount = null;
  let consecutiveFailures = 0;
  const allTransitions = [];
  const steps = [];
  let lastStep = null;

  for (let iteration = 1; iteration <= maxIterations; iteration++) {
    const step = await stepDesignLoop({
      ...initialCtx,
      target: curTarget,
      prevTarget,
      iteration,
      maxIterations,
      consecutiveFailures,
      prevFindingsCount,
      doneGateInput: typeof initialCtx.doneGateInput === "function"
        ? initialCtx.doneGateInput({ iteration, target: curTarget })
        : initialCtx.doneGateInput,
    }, deps);
    steps.push(step);
    allTransitions.push(...step.transitions);
    lastStep = step;
    if (step.state === "DONE" || step.state === "HALT") {
      return {
        state: step.state,
        iteration,
        reason: step.reason,
        verdict: step.verdict,
        steps,
        transitions: allTransitions,
        lastStep,
        criticAgent: CRITIC_AGENT,
      };
    }
    prevTarget = curTarget;
    if (step.patchResult?.target) curTarget = step.patchResult.target;
    prevFindingsCount = step.failCount;
    consecutiveFailures = step.consecutiveFailures;
    if (step.state === "PATCH" && iteration < maxIterations) {
      allTransitions.push("PATCH->MEASURE");
    } else if (step.state === "CRITIC") {
      // Tanpa patchRunner, berhenti di CRITIC agar caller (orchestrator/subagent) melanjutkan PATCH
      return {
        state: "CRITIC",
        iteration,
        reason: step.reason,
        verdict: null,
        steps,
        transitions: allTransitions,
        lastStep,
        criticAgent: CRITIC_AGENT,
      };
    }
  }

  return {
    state: "HALT",
    iteration: maxIterations,
    reason: "n-habis",
    verdict: null,
    steps,
    transitions: allTransitions,
    lastStep,
    criticAgent: CRITIC_AGENT,
  };
}

function readLastHistoryState(stateDir) {
  const file = join(resolve(stateDir), "loop-history.jsonl");
  if (!existsSync(file)) return { prevFindingsCount: null, consecutiveFailures: 0 };
  const records = [];
  for (const line of readFileSync(file, "utf8").split(/\r?\n/)) {
    if (!line.trim()) continue;
    try {
      records.push(JSON.parse(line));
    } catch { /* skip malformed line */ }
  }
  if (records.length === 0) return { prevFindingsCount: null, consecutiveFailures: 0 };
  const last = records[records.length - 1];
  const prevFindingsCount = Number.isFinite(Number(last.findings)) ? Number(last.findings) : null;
  let consecutiveFailures = 0;
  for (let i = records.length - 1; i >= 0; i -= 1) {
    if (records[i].pass === false) consecutiveFailures += 1;
    else break;
  }
  return { prevFindingsCount, consecutiveFailures };
}

export function parseLoopCliArgs(argv = []) {
  const out = {
    target: null,
    designPath: null,
    iteration: 1,
    maxIterations: 8,
    workspace: ".",
    prevTarget: null,
    prevFindings: null,
    consecutiveFailures: null,
    criticScores: null,
  };

  const readVal = (idx, flag) => {
    const val = argv[idx + 1];
    if (val === undefined || String(val).startsWith("--")) {
      throw new Error(`Missing value for ${flag}`);
    }
    return val;
  };

  const parseIntStrict = (raw, flag, minVal) => {
    const n = Number(raw);
    if (!Number.isInteger(n) || n < minVal) {
      throw new Error(`${flag} must be an integer >= ${minVal}, got "${raw}"`);
    }
    return n;
  };

  for (let i = 0; i < argv.length; i += 1) {
    const a = argv[i];
    if (a === "--target") {
      out.target = readVal(i, a);
      i += 1;
    } else if (a === "--design") {
      out.designPath = readVal(i, a);
      i += 1;
    } else if (a === "--iteration") {
      out.iteration = parseIntStrict(readVal(i, a), a, 1);
      i += 1;
    } else if (a === "--max-iterations") {
      out.maxIterations = parseIntStrict(readVal(i, a), a, 1);
      i += 1;
    } else if (a === "--workspace") {
      out.workspace = readVal(i, a);
      i += 1;
    } else if (a === "--prev-target") {
      out.prevTarget = readVal(i, a);
      i += 1;
    } else if (a === "--prev-findings") {
      out.prevFindings = parseIntStrict(readVal(i, a), a, 0);
      i += 1;
    } else if (a === "--consecutive-failures") {
      out.consecutiveFailures = parseIntStrict(readVal(i, a), a, 0);
      i += 1;
    } else if (a === "--critic-scores") {
      const raw = readVal(i, a);
      try {
        out.criticScores = JSON.parse(raw);
      } catch (e) {
        throw new Error(`Invalid JSON for --critic-scores: ${e.message}`);
      }
      i += 1;
    } else {
      throw new Error(`Unknown flag: ${a}`);
    }
  }

  if (!out.target) {
    throw new Error("--target is required");
  }
  return out;
}

async function runCli() {
  let opts;
  try {
    opts = parseLoopCliArgs(process.argv.slice(2));
  } catch (err) {
    console.error(`design-loop error: ${err.message}`);
    console.error(USAGE);
    process.exit(1);
  }

  try {
    const stateDir = defaultStateDir(opts.workspace);
    let design = null;
    let designFile;
    if (opts.designPath) {
      designFile = resolve(opts.designPath);
      design = parseDesignFile(designFile);
    }

    let prevFindingsCount = opts.prevFindings;
    let consecutiveFailures = opts.consecutiveFailures;
    if (opts.iteration > 1 && (prevFindingsCount === null || consecutiveFailures === null)) {
      const hist = readLastHistoryState(stateDir);
      if (prevFindingsCount === null) prevFindingsCount = hist.prevFindingsCount;
      if (consecutiveFailures === null) consecutiveFailures = hist.consecutiveFailures;
    }

    const result = await stepDesignLoop({
      target: opts.target,
      prevTarget: opts.prevTarget,
      iteration: opts.iteration,
      maxIterations: opts.maxIterations,
      workspace: opts.workspace,
      stateDir,
      design,
      designFile,
      prevFindingsCount,
      consecutiveFailures: consecutiveFailures ?? 0,
    });

    if (opts.criticScores && typeof opts.criticScores === "object") {
      const values = Object.values(opts.criticScores).filter((v) => typeof v === "number");
      result.criticScores = opts.criticScores;
      result.criticScoresPass = values.length > 0 && values.every((v) => v >= 8);
    }

    console.log(JSON.stringify(result, null, 2));
    process.exit(result.state === "HALT" ? 2 : 0);
  } catch (err) {
    console.error(`design-loop runtime error: ${err?.message ?? err}`);
    process.exit(1);
  }
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  runCli();
}
