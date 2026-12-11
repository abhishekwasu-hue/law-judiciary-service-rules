// Artifact build: in-page replacements for the Cloudflare Worker's /api/* endpoints (cloudflare/worker.js), over the
// `db`, `assets`, `downloads` and `mcp` capabilities. Responses and error shapes follow worker.js closely enough for the
// UI (ApiError(status, error, body) exactly as lib/api.ts builds it from a Worker answer).
//
// Hidden / harmless in this build (owner / infra only — nothing to configure inside a claude.ai page):
//   GET/PUT /api/settings (API keys, models, budgets, GitHub, Supabase) → {} / {ok:true}, nothing stored;
//   POST /api/members → Marathi refusal (people are added through the page's share menu);
//   /api/setup → already configured; /api/runs/sweep → no-op; /api/spend → this month's runs.cost_usd, limit $1000,
//   nothing reserved, max_parallel 1; /api/engine/* → not served (the cloud worker writes the db directly);
//   monthly budget gate (402) and the GitHub/AI-key "Settings" gate (412) → never refused.
import { ApiError } from '../api';
import { DESKS, OFFICE_OUTPUT_KEYS, OFFICE_WORK_TYPE, WORK_TYPES } from '../constants';
import { cap, isDbFail, needDb, nowIso, type AssetErr, type DbErr, type McpErr } from './runtime';
import { getRow, grFiles, grStoragePath, insertRow, listRows, patchRow, queryRows, setActor, viewer, type GrFile, type Row } from './db';
import { UPLOAD_MAX_BYTES, UPLOAD_MAX_MB } from '../limits';

// ---------- texts (same as worker.js) ----------
const CASE_FIELDS = ['cr_no', 'cr_year', 'file_no', 'subject', 'category', 'priority', 'employee_name', 'post', 'office', 'received_from', 'received_via', 'inward_date', 'due_date', 'desk', 'work_type', 'nasti_no'];
const DESK_IDS: readonly string[] = DESKS.map(d => d.id);
const WORK_IDS: readonly string[] = [...WORK_TYPES.map(w => w.id), OFFICE_WORK_TYPE];
const BAD_DESK = 'विभाग / कार्यासन योग्य नाही. कृपया यादीतील पर्याय निवडावा, ही विनंती.';
const BAD_WORK_TYPE = 'कामाची श्रेणी योग्य नाही. कृपया यादीतील पर्याय निवडावा, ही विनंती.';
const NASTI_NO_MAX = 100;
const BAD_NASTI_NO = `नस्ती क्रमांक योग्य नाही. कृपया तो जास्तीत जास्त ${NASTI_NO_MAX} अक्षरांत नमूद करावा, ही विनंती.`;
const PROFILE_KEYS = ['display_name', 'designation', 'office', 'mine'] as const;
const PROFILE_MAX = 120;
const PROFILE_LABELS: Record<string, string> = { display_name: 'नाव', designation: 'पदनाम', office: 'कार्यालय', mine: 'आपल्याकडे असलेले स्थान' };
const FILE_KINDS = ['proposal', 'extra_doc', 'reply', 'approval', 'court_notice', 'gr', 'template'];
/** कार्यालयीन काम (office task): its inputs are extra_doc / template rows; the run's outputs are OFFICE_OUTPUT_KEYS. */
const OFFICE_INPUT_KINDS = ['extra_doc', 'template'];
const OFFICE_ONLY_EXT = ['.xls', '.xlsx', '.csv', '.ppt', '.pptx', '.txt'];
const OFFICE_NEED = 'कृपया कामाची सूचना नमूद करावी, ही विनंती.';
const OFFICE_INSTR_MAX = 4000;
const OFFICE_INSTR_LONG = `कृपया सूचना ${OFFICE_INSTR_MAX} अक्षरांच्या मर्यादेत नमूद करावी, ही विनंती.`;
const BAD_OFFICE_OUTPUTS = 'तयार करावयाच्या फाइलची निवड योग्य नाही. कृपया पान पुन्हा उघडून निवड करावी, ही विनंती.';
const DRAFT_KEYS = ['letter', 'reminder', 'gr', 'corrigendum', 'circular', 'memo', 'notification', 'parawise',
  'do_letter', 'uo_note', 'endorsement', 'office_order', 'press_note', 'addendum', 'affidavit', 'lq'];
const BAD_OUTPUTS = 'मसुद्यांची निवड योग्य नाही. कृपया पान पुन्हा उघडून निवड करावी, ही विनंती.';
const LETTER_STATUS = ['मसुदा', 'पाठवले', 'उत्तर प्राप्त', 'स्मरणपत्र'];
const MAX_UPLOAD = UPLOAD_MAX_BYTES;
const UPLOAD_TYPES: Record<string, string> = { '.pdf': 'application/pdf', '.doc': 'application/msword',
  '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
  '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.png': 'image/png', '.tif': 'image/tiff', '.tiff': 'image/tiff',
  // office tasks only (OFFICE_ONLY_EXT)
  '.xls': 'application/vnd.ms-excel', '.xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
  '.csv': 'text/csv', '.ppt': 'application/vnd.ms-powerpoint',
  '.pptx': 'application/vnd.openxmlformats-officedocument.presentationml.presentation', '.txt': 'text/plain' };
const BAD_OFFICE_FILE_TYPE = 'हा फाइल-प्रकार स्वीकारता येत नाही. कृपया PDF, Word, Excel, CSV, PPT, TXT किंवा प्रतिमा फाइल जोडावी, ही विनंती.';
const BAD_FILE_TYPE = 'हा फाइल-प्रकार स्वीकारता येत नाही. कृपया PDF, Word (DOC / DOCX) किंवा प्रतिमा (JPG / PNG / TIF) फाइल जोडावी, ही विनंती.';
const CLOSED_STAGE = 'बंद';
const CASE_CLOSED = 'हे प्रकरण बंद आहे. प्रक्रिया सुरू करण्यापूर्वी कृपया प्रकरणाचा टप्पा बदलावा, ही विनंती.';
const EDIT_TARGETS = ['note', 'letter', 'order', 'parawise', 'affidavit', 'lq', 'package'];
const EDIT_MSG_MAX = 2000;
const EDIT_ATTACH_MAX = 5;
const EDIT_ATTACH_KINDS = ['gr', 'extra_doc', 'reply', 'approval', 'court_notice'];
const NO_SPEC = "हे प्रकरण या सुविधेपूर्वीचे असल्याने सुधारणा-फाइल उपलब्ध नाही. कृपया 'पुन्हा तयार करा' हा पर्याय वापरावा, ही विनंती.";
const BAD_EDIT_TARGET = 'सुधारणा कोठे करावयाची हे यादीतील पर्यायांतून कृपया निवडावे, ही विनंती.';
const EDIT_MSG_EMPTY = 'कृपया सुधारणा-संदेश नमूद करावा, ही विनंती.';
const EDIT_MSG_LONG = `कृपया सुधारणा-संदेश ${EDIT_MSG_MAX} अक्षरांच्या मर्यादेत नमूद करावा, ही विनंती.`;
const BAD_ATTACH = `जोडलेल्या फाइल चुकीच्या — या प्रकरणाच्या जास्तीत जास्त ${EDIT_ATTACH_MAX} फाइल (GR / इतर कागदपत्र / उत्तर / मान्यता / नोटीस) कृपया जोडाव्यात, ही विनंती.`;
const STALE_MS = 3.5 * 3600 * 1000;
// artifact-only texts
const FIRE_FAILED = 'प्रक्रिया प्रतीक्षा-यादीत नोंदवली आहे; मात्र काम सुरू करणारी सेवा आत्ता सुरू करता आली नाही. ती सुरू झाल्यावर ही प्रक्रिया क्रमाने होईल. कृपया थोड्या वेळाने पुन्हा प्रयत्न करावा, ही विनंती.';
// No Latin product names in these texts: lib/api.ts humanError hides reasons with developer words from staff.
const FIRE_TEXT: Record<string, string> = {
  approval_required: "प्रक्रिया प्रतीक्षा-यादीत नोंदवली आहे; मात्र काम सुरू करण्यासाठी आपली परवानगी आवश्यक आहे. पान 'क्लॉड कोड रिमोट' जोडणी वापरण्याची परवानगी विचारेल तेव्हा ती द्यावी व नंतर '▶ पुन्हा सुरू करा' दाबावे, ही विनंती.",
  no_trigger: 'प्रक्रिया प्रतीक्षा-यादीत नोंदवली आहे. या खात्यातून काम सुरू करता येत नाही — काम पानाच्या मालकांच्या खात्यातून, किंवा मालकांनी या खात्यासाठी काम-व्यवस्था जोडल्यानंतरच सुरू होते. कृपया मालकांना कळवावे, ही विनंती.',
  connection: "प्रक्रिया प्रतीक्षा-यादीत नोंदवली आहे; मात्र काम सुरू करणारी जोडणी या दृश्यात उपलब्ध नाही. कृपया हे पान क्लॉडच्या संकेतस्थळावर (मूळ दुव्यावरून) उघडून जोडणीची परवानगी द्यावी व '▶ पुन्हा सुरू करा' दाबावे, ही विनंती.",
};
const CONNECTION_CODES = ['server_not_connected', 'not_in_manifest', 'needs_reauth', 'blocked_by_policy', 'mcp_unavailable'];
/** Marathi text for a failed firing code (runs.dispatch_error), for the UI under a waiting run. */
export function fireFailText(code: string | null | undefined): string {
  const c = String(code || '');
  if (FIRE_TEXT[c]) return FIRE_TEXT[c];
  if (CONNECTION_CODES.includes(c)) return FIRE_TEXT.connection;
  return FIRE_FAILED;
}
const RUN_WAITING = "पूर्वीची प्रक्रिया सुरू झालेली नाही — 'पुन्हा सुरू करा' वापरावे, ही विनंती.";
const RUN_NOT_WAITING = 'ही प्रक्रिया आधीच सुरू झाली आहे किंवा पूर्ण झाली आहे; ती पुन्हा सुरू करण्याची आवश्यकता नाही.';
const READ_ONLY = 'आपल्याला या पानावर फक्त पाहण्याची परवानगी आहे; माहिती बदलता येत नाही. आवश्यक असल्यास कृपया मालकांना कळवावे, ही विनंती.';
const DL_BUSY = 'फाइल जतन करण्याची आधीची विनंती अजून उघडी आहे. कृपया ती पूर्ण करून थोड्या वेळाने पुन्हा प्रयत्न करावा, ही विनंती.';
const GR_STALE_MS = 30 * 60 * 1000;
const GR_REQUESTED = 'हा GR या पानावर अजून उपलब्ध नाही. तो मागविण्याची नोंद केली आहे; थोड्या वेळाने पुन्हा उघडावा, ही विनंती.';
const GR_BAD_CODE = 'सांकेतांक 16 ते 20 अंकी असावा. कृपया योग्य सांकेतांक नमूद करावा, ही विनंती.';
// E-F9: two meanings only — the store is not available in this view (runtime NO_DB_TEXT / NO_ASSETS: open the page from
// its own link), or an index has not been added to the page yet (tell the owner).
const SEARCH_MISSING = 'नियम-उतारे शोधाची सूची या पानावर अजून जोडलेली नाही. कृपया मालकांना कळवावे, ही विनंती.';
const NO_ASSETS = 'या दृश्यात फाइल-साठा उपलब्ध नाही. कृपया हे पान त्याच्या मूळ दुव्यावरून (शेअर केलेल्या लिंकवरून) उघडावे, ही विनंती.';
const MEMBERS_HERE = 'या पानावर सदस्य पानाच्या "शेअर" पर्यायातून जोडावेत, ही विनंती.';

const fail = (status: number, error: string, extra: Row = {}): never => { throw new ApiError(status, error, { error, ...extra }); };
/** A db rejection (Marathi DbFail) as an ApiError: message db_<code>, data.reason the Marathi text (A-M5). */
function asApi(e: unknown): unknown {
  if (!isDbFail(e)) return e;
  const status = e.dbCode === 'invalid_argument' ? 403 : e.dbCode === 'quota_exceeded' ? 507 : 503;
  return new ApiError(status, e.code, { error: e.code, reason: e.message });
}
const guard = <A extends unknown[], R>(fn: (...a: A) => Promise<R>) => (...a: A): Promise<R> => fn(...a).catch((e: unknown) => { throw asApi(e); });
const bad = (msg: string, s = 400): never => fail(s, msg);
const isId = (v: unknown) => /^\d+$/.test(String(v ?? ''));
const istToday = () => new Date().toLocaleDateString('en-CA', { timeZone: 'Asia/Kolkata' });

async function me(): Promise<string> {
  const v = await viewer();
  setActor(v.id);
  return v.id;
}
async function log(case_id: unknown, action: string, detail: Row = {}) {
  await insertRow('activity', { case_id: case_id ?? null, actor: await me(), action, detail });
}
async function caseRow(id: unknown): Promise<Row | null> {
  return isId(id) ? getRow('cases', Number(id)) : null;
}
async function setStage(c: Row, stage: string) {
  if (c.stage !== stage) await patchRow('cases', c, { stage });
}

// ---------- worker trigger (cloud worker processes queued runs / GR requests) ----------
/** Outcome of one firing. ok: fired. unsure: the answer was ambiguous (the task may have started). code: short code. */
export interface Fire { ok: boolean; unsure: boolean; code: string | null; detail: string }
const AMBIGUOUS = ['cancelled', 'server_unavailable'];
const LIFECYCLE = ['not_granted', 'capability_disabled', 'capability_removed'];
const KNOWN_MCP = ['needs_reauth', 'server_not_connected', 'selection_required', 'server_not_found', 'server_unavailable', 'not_in_manifest',
  'blocked_by_policy', 'self_only', 'approval_required', 'tool_error', 'bad_request', 'cancelled', 'rate_limited', 'upstream_error',
  'not_granted', 'capability_disabled', 'capability_removed', 'transform_error', 'consent_required', 'user_changed'];
/** mcp rejection → definite / ambiguous (contract §1; mcp.d.ts: unknown codes = upstream_error). */
export function classifyMcp(e: unknown): Fire {
  const x = (e || {}) as McpErr;
  const raw = typeof x.code === 'string' ? x.code : '';
  const code = KNOWN_MCP.includes(raw) ? raw : 'upstream_error';
  const detail = `${raw || 'error'}: ${String(x.message ?? e).slice(0, 200)}`;
  if (AMBIGUOUS.includes(code) || (code === 'upstream_error' && x.retryable !== true)) return { ok: false, unsure: true, code, detail };
  if (LIFECYCLE.includes(code)) return { ok: false, unsure: false, code: 'mcp_unavailable', detail };
  if (code === 'consent_required') return { ok: false, unsure: false, code: 'approval_required', detail };
  if (code === 'upstream_error') return { ok: false, unsure: false, code: 'error', detail }; // retryable: never reached the connector
  return { ok: false, unsure: false, code, detail };
}
/** mcp fire_trigger. A scheduled task fires only from its own account: the owner (or a page without the `user`
 *  capability) uses meta/config.triggers[<id>] || trigger_id; any other viewer only meta/config.triggers[<own id>],
 *  else `no_trigger` (the owner's trigger is never called for them). */
async function fireWorker(): Promise<Fire> {
  try {
    const db = await needDb();
    const cfg = (await db.doc('meta/config').get()).data() as { trigger_id?: unknown; triggers?: Record<string, unknown> } | undefined;
    const v = await viewer();
    const own = v.id && cfg?.triggers && typeof cfg.triggers === 'object' ? cfg.triggers[v.id] : undefined;
    const id = typeof own === 'string' && own ? own : v.isOwner ? cfg?.trigger_id : undefined;
    if (typeof id !== 'string' || !id)
      return v.isOwner ? { ok: false, unsure: false, code: 'error', detail: 'meta/config.trigger_id missing' }
        : { ok: false, unsure: false, code: 'no_trigger', detail: `no trigger for viewer ${v.id}` };
    const mcp = await cap('mcp');
    if (!mcp) return { ok: false, unsure: false, code: 'mcp_unavailable', detail: 'mcp capability unavailable' };
    try {
      await mcp.callTool('Claude Code Remote', 'fire_trigger', { trigger_id: id });
    } catch (e) {
      return classifyMcp(e);
    }
    return { ok: true, unsure: false, code: null, detail: '' };
  } catch (e) {
    return { ok: false, unsure: false, code: 'error', detail: String((e as Error)?.message || e).slice(0, 200) };
  }
}

// ---------- /api/me ----------
const profileOf = (r: Row | null) => Object.fromEntries(PROFILE_KEYS.map(k => [k, r && r[k] != null ? String(r[k]) : ''])) as Record<(typeof PROFILE_KEYS)[number], string>;
/** The viewer's members row: written only when the viewer may write; role = the computed role (an old non-owner
 *  row with role 'owner' is corrected); a read-only viewer's row is only read. */
async function ownerRow(): Promise<Row | null> {
  const v = await viewer();
  setActor(v.id);
  let m = await getRow('members', v.id);
  if (!v.canWrite) return m;
  if (!m) m = await insertRow('members', { user_id: v.id, email: v.email || (v.isOwner ? 'owner' : ''), role: v.role, display_name: v.name || null });
  else if (m.role !== v.role) m = await patchRow('members', m, { role: v.role });
  return m;
}
async function getMe() {
  const v = await viewer();
  let m: Row | null = null;
  try { m = await ownerRow(); } catch { /* db unavailable / refused: the page still opens with the computed role */ }
  return { id: v.id, email: v.email, role: v.role, profile: profileOf(m) };
}
async function patchMe(b: unknown) {
  if (!b || typeof b !== 'object' || Array.isArray(b)) bad('माहिती पाठवली नाही');
  const body = b as Row, row: Row = {};
  for (const k of PROFILE_KEYS) {
    if (!(k in body)) continue;
    const v = body[k];
    if (v !== null && typeof v !== 'string') bad(`${PROFILE_LABELS[k]}: मजकूर असावा`);
    const t = String(v || '').trim();
    if (t.length > PROFILE_MAX) bad(`${PROFILE_LABELS[k]}: जास्तीत जास्त ${PROFILE_MAX} अक्षरे`);
    row[k] = t || null;
  }
  if (!Object.keys(row).length) bad('बदलण्यासाठी माहिती नाही');
  const v = await viewer();
  if (!v.canWrite) fail(403, 'read-only', { reason: READ_ONLY });
  const cur = await ownerRow();
  const m = cur ? await patchRow('members', cur, row) : null;
  return { id: v.id, email: v.email, role: v.role, profile: profileOf(m) };
}

// ---------- cases ----------
function cleanNastiNo(row: Row): boolean {
  const v = row.nasti_no;
  if (v === null) return true;
  if (typeof v !== 'string') return false;
  const t = v.trim();
  if (t.length > NASTI_NO_MAX) return false;
  row.nasti_no = t || null;
  return true;
}
async function findCrDup(crNo: unknown, crYear: unknown, exceptId: number | null = null): Promise<number | null> {
  if (crNo == null || crNo === '' || crYear == null || crYear === '') return null;
  const n = String(crNo).trim().replace(/^0+(?=\d)/, '');
  const re = new RegExp(`^0*${n.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}$`);
  const hit = (await listRows('cases'))
    .filter(c => re.test(String(c.cr_no ?? '')) && String(c.cr_year ?? '') === String(crYear).trim() && Number(c.id) !== exceptId)
    .sort((a, b) => Number(a.id) - Number(b.id));
  return hit.length ? Number(hit[0].id) : null;
}
function checkCaseRow(row: Row) {
  if (row.desk != null && !DESK_IDS.includes(String(row.desk))) bad(BAD_DESK);
  if (row.work_type != null && !WORK_IDS.includes(String(row.work_type))) bad(BAD_WORK_TYPE);
  if ('nasti_no' in row && !cleanNastiNo(row)) bad(BAD_NASTI_NO);
}
async function createCase(b: Row) {
  if (b.cr_no && !/^\d+$/.test(String(b.cr_no))) bad('cr_no: digits only');
  if (b.cr_year && !/^\d{4}$/.test(String(b.cr_year))) bad('cr_year: 4 digits');
  const row: Row = Object.fromEntries(CASE_FIELDS.filter(k => b[k] !== undefined && b[k] !== '').map(k => [k, b[k]]));
  checkCaseRow(row);
  if (row.nasti_no === null) delete row.nasti_no;
  if (row.cr_year != null) row.cr_year = Number(row.cr_year);
  const dup = await findCrDup(row.cr_no, row.cr_year);
  if (dup !== null) fail(409, 'duplicate_cr', { existing_id: dup });
  const c = await insertRow('cases', row);
  await log(c.id, 'case_created', { cr: c.cr_no ? `${c.cr_no}/${c.cr_year || ''}` : '' });
  return c;
}
async function updateCase(id: number, b: unknown) {
  if (!b || typeof b !== 'object') bad('body required');
  const body = b as Row;
  const row: Row = Object.fromEntries(CASE_FIELDS.filter(k => k in body).map(k => [k, body[k] === '' || body[k] === undefined ? null : body[k]]));
  if (!Object.keys(row).length) bad('nothing to change');
  if ('subject' in row && row.subject === null) row.subject = '';
  if (row.cr_no != null && !/^\d+$/.test(String(row.cr_no).trim())) bad('cr_no: digits only');
  if (row.cr_year != null && !/^\d{4}$/.test(String(row.cr_year).trim())) bad('cr_year: 4 digits');
  checkCaseRow(row);
  if (row.cr_no != null) row.cr_no = String(row.cr_no).trim();
  if (row.cr_year != null) row.cr_year = Number(String(row.cr_year).trim());
  const cur = await caseRow(id);
  if (!cur) return bad('case not found', 404);
  const crNo = 'cr_no' in row ? row.cr_no : cur.cr_no, crYear = 'cr_year' in row ? row.cr_year : cur.cr_year;
  const crChanged = ('cr_no' in row || 'cr_year' in row) && (String(crNo ?? '') !== String(cur.cr_no ?? '') || String(crYear ?? '') !== String(cur.cr_year ?? ''));
  if (crChanged) {
    const dup = await findCrDup(crNo, crYear, id);
    if (dup !== null) fail(409, 'duplicate_cr', { existing_id: dup });
  }
  const c = await patchRow('cases', cur, row);
  await log(id, 'case_updated', { fields: Object.keys(row), ...(crChanged ? { cr: crNo ? `${crNo}/${crYear || ''}` : '' } : {}) });
  return c;
}

// ---------- runs ----------
const isActive = (r: Row) => (r.state === 'queued' || r.state === 'running')
  && (r.dispatched_at == null || Date.now() - Date.parse(String(r.dispatched_at)) < STALE_MS || Date.now() - Date.parse(String(r.created_at)) < STALE_MS);
async function activeRun(caseId: number): Promise<Row | null> {
  const act = (await listRows('runs')).filter(r => Number(r.case_id) === caseId && isActive(r)).sort((a, b) => Number(b.id) - Number(a.id));
  return act[0] || null;
}
const isWaiting = (r: Row) => r.state === 'queued' && r.dispatched_at == null;
/** run_started logged for this full run already? (activity of the case, server-side filter) */
async function startedLogged(run: Row): Promise<boolean> {
  const db = await needDb();
  const rows = await queryRows('activity', db.collection('activity').where('case_id', '==', Number(run.case_id)).where('action', '==', 'run_started').limit(200));
  return rows.some(a => Number((a.detail as Row | null)?.run_id) === Number(run.id));
}
/** Fire the worker for a queued run (contract §1), bookkeeping on every firing: dispatch_tries + 1;
 *  success → dispatched_at now, dispatch_error / dispatch_unsure null; ambiguous → dispatched_at now, dispatch_unsure
 *  true; definite failure → dispatched_at null, dispatch_error = code, and ApiError 502 trigger_failed
 *  {reason, detail, run_id, code}. A full run's first dispatch also sets case stage + activity run_started. */
async function dispatch(run: Row, c: Row | null, started: Row | null): Promise<Row> {
  const f = await fireWorker();
  const fresh = (await getRow('runs', run.id)) || run;
  const tries = (Number(fresh.dispatch_tries) || 0) + 1;
  if (!f.ok && !f.unsure) {
    await patchRow('runs', fresh, { dispatched_at: null, dispatch_error: f.code, dispatch_unsure: null, dispatch_tries: tries });
    await log(run.case_id, 'run_dispatch_failed', { run_id: run.id, code: f.code, error: f.detail });
    fail(502, 'trigger_failed', { reason: fireFailText(f.code), detail: f.detail, run_id: run.id, code: f.code });
  }
  const next = await patchRow('runs', fresh, { dispatched_at: nowIso(), dispatch_error: null, dispatch_unsure: f.unsure ? true : null, dispatch_tries: tries });
  if (f.unsure) await log(run.case_id, 'run_dispatch_unsure', { run_id: run.id, code: f.code, error: f.detail });
  if (started) {
    const first = started.__new === true || !(await startedLogged(run));
    delete started.__new;
    if (first) {
      if (c) await setStage(c, 'अभ्यास चालू');
      await log(run.case_id, 'run_started', started);
    }
  }
  return next;
}
const startedOf = (r: Row, isNew: boolean): Row => ({ run_id: r.id, instructions: r.instructions || '', outputs: r.outputs ?? null, ...(isNew ? { __new: true } : {}) });
/** POST /api/run/<id>/fire — re-fire a run that is still queued (full or edit). */
async function fireRun(id: number) {
  const run = await getRow('runs', id);
  if (!run) return bad('not found', 404);
  if (run.state !== 'queued') return fail(409, 'run_not_waiting', { reason: RUN_NOT_WAITING, run_id: id });
  const c = await caseRow(run.case_id);
  return dispatch(run, c, run.kind === 'edit' ? null : startedOf(run, false));
}
async function startRun(b: Row) {
  const { case_id, instructions, outputs } = b;
  if (!isId(case_id)) bad('case_id required');
  const caseId = Number(case_id);
  const c = await caseRow(caseId);
  const office = !!c && c.work_type === OFFICE_WORK_TYPE;
  const keys: readonly string[] = office ? OFFICE_OUTPUT_KEYS : DRAFT_KEYS;
  let outs: string[] | null = office ? [] : null;
  if (outputs !== undefined && outputs !== null) {
    if (!Array.isArray(outputs) || outputs.length > 32 || outputs.some(k => typeof k !== 'string' || !keys.includes(k))) bad(office ? BAD_OFFICE_OUTPUTS : BAD_OUTPUTS);
    outs = keys.filter(k => (outputs as string[]).includes(k));
  }
  if (c && c.stage === CLOSED_STAGE) fail(409, 'case_closed', { reason: CASE_CLOSED });
  if (office) {
    // office task: the instruction is the work; files are optional (the instruction may carry the data itself)
    const t = typeof instructions === 'string' ? instructions.trim() : '';
    if (!t) bad(OFFICE_NEED);
    if (t.length > OFFICE_INSTR_MAX) bad(OFFICE_INSTR_LONG);
  } else {
    const files = await listRows('case_files');
    if (!files.some(f => Number(f.case_id) === caseId && f.kind === 'proposal')) bad('upload the proposal PDF first');
  }
  if (!c) return bad('case not found', 404);
  const active = await activeRun(caseId);
  if (active) {
    // a run left waiting by a failed firing: fire again instead of refusing (the user's retry)
    if (isWaiting(active) && active.kind !== 'edit') {
      const r = await dispatch(active, c, startedOf(active, false));
      return { ...r, queued: false };
    }
    if (isWaiting(active)) fail(409, 'run_waiting', { run_id: active.id, reason: RUN_WAITING });
    fail(409, 'run_active', { run_id: active.id });
  }
  const run = await insertRow('runs', { case_id: caseId, instructions: instructions || null, created_by: await me(), outputs: outs, kind: 'full', dispatch_tries: 0 });
  const r = await dispatch(run, c, startedOf(run, true));
  return { ...r, queued: false };
}
async function startEdit(b: unknown) {
  if (!b || typeof b !== 'object' || Array.isArray(b)) bad('माहिती पाठवली नाही');
  const body = b as Row;
  if (!isId(body.case_id)) bad('case_id required');
  const caseId = Number(body.case_id);
  if (!EDIT_TARGETS.includes(String(body.target))) bad(BAD_EDIT_TARGET);
  const c = await caseRow(caseId);
  if (c && c.stage === CLOSED_STAGE) fail(409, 'case_closed', { reason: CASE_CLOSED });
  if (typeof body.message !== 'string' || !body.message.trim()) bad(EDIT_MSG_EMPTY);
  const message = String(body.message).trim();
  if (message.length > EDIT_MSG_MAX) bad(EDIT_MSG_LONG);
  const files = (await listRows('case_files')).filter(f => Number(f.case_id) === caseId);
  let attachments: number[] = [];
  if (body.attachments !== undefined && body.attachments !== null) {
    const a = body.attachments;
    if (!Array.isArray(a) || a.length > EDIT_ATTACH_MAX || a.some(x => (typeof x !== 'number' && typeof x !== 'string') || !isId(x))) bad(BAD_ATTACH);
    attachments = [...new Set((a as unknown[]).map(Number))];
    const rows = files.filter(f => attachments.includes(Number(f.id)));
    if (rows.length !== attachments.length || rows.some(r => !EDIT_ATTACH_KINDS.includes(String(r.kind)))) bad(BAD_ATTACH);
  }
  if (!files.some(f => f.kind === 'spec' && f.original_name === 'spec.json')) fail(409, 'no_spec', { reason: NO_SPEC });
  if (!c) return bad('case not found', 404);
  const active = await activeRun(caseId);
  if (active && isWaiting(active)) fail(409, 'run_waiting', { run_id: active.id, reason: RUN_WAITING });
  if (active) fail(409, 'run_active', { run_id: active.id });
  const run = await insertRow('runs', { case_id: caseId, kind: 'edit', edit_target: body.target, edit_message: message, edit_attachments: attachments, created_by: await me(), dispatch_tries: 0 });
  await log(caseId, 'edit_requested', { run_id: run.id, target: body.target, message, attachments });
  const r = await dispatch(run, c, null);
  return { ...r, kind: 'edit' };
}
async function spend() {
  const month = new Date(Date.now() + 5.5 * 3600 * 1000).toISOString().slice(0, 7);
  const monthOf = (iso: unknown) => new Date(Date.parse(String(iso)) + 5.5 * 3600 * 1000).toISOString().slice(0, 7);
  let runs: Row[] = [];
  try { runs = await listRows('runs'); } catch { /* db unavailable */ }
  const mine = runs.filter(r => r.created_at && monthOf(r.created_at) === month);
  const spent = mine.reduce((s, r) => s + (Number(r.cost_usd) || 0), 0);
  return { month, spent_usd: Math.round(spent * 100) / 100, limit_usd: 1000, runs: mine.filter(r => r.kind !== 'edit').length,
    reserved_usd: 0, active_runs: runs.filter(r => r.state === 'queued' || r.state === 'running').length, max_parallel: 1 };
}

// ---------- letters ----------
async function createLetter(b: Row) {
  const row: Row = Object.fromEntries(['case_id', 'ref_no', 'addressed_to', 'sent_date', 'reply_due', 'status'].filter(k => b[k]).map(k => [k, b[k]]));
  if (!isId(row.case_id)) bad('case_id required');
  row.case_id = Number(row.case_id);
  if (row.status && !LETTER_STATUS.includes(String(row.status))) bad(`status: one of ${LETTER_STATUS.join(', ')}`);
  const c = await caseRow(row.case_id);
  if (!c) return bad('case not found', 404);
  const l = await insertRow('letters', row);
  if (row.sent_date) await setStage(c, 'पत्र पाठवले (माहिती प्रतीक्षेत)');
  await log(row.case_id, 'letter_saved', row);
  return l;
}
async function updateLetter(id: number, b: Row) {
  const row: Row = Object.fromEntries(['ref_no', 'addressed_to', 'sent_date', 'reply_due', 'reply_received_date', 'status'].filter(k => k in b).map(k => [k, b[k] || null]));
  if ('status' in row && !LETTER_STATUS.includes(String(row.status))) bad(`status: one of ${LETTER_STATUS.join(', ')}`);
  const cur = await getRow('letters', id);
  if (!cur) return bad('not found', 404);
  const l = await patchRow('letters', cur, row);
  if (row.sent_date) { const c = await caseRow(l.case_id); if (c) await setStage(c, 'पत्र पाठवले (माहिती प्रतीक्षेत)'); }
  await log(l.case_id, 'letter_updated', { letter_id: l.id, ...row });
  return l;
}

// ---------- files: assets, or base64 text parts ----------
const ASSET_TYPES = ['application/pdf', 'image/jpeg', 'image/png'];
const DIRECT_MAX = 19 * 1024 * 1024;
const PART_RAW = 3 * 4_800_000;   // 14.4 MB raw → 19.2 MB of base64 text per part (asset limit 20 MiB)
function magicOk(ext: string, b: Uint8Array): boolean {
  const sw = (sig: number[], at = 0) => sig.every((x, i) => b[at + i] === x);
  const asc = (s: string) => [...s].map(c => c.charCodeAt(0));
  if (ext === '.pdf') { const p = asc('%PDF-'); for (let i = 0; i + p.length <= b.length; i++) if (sw(p, i)) return true; return false; }
  if (ext === '.doc') return sw([0xD0, 0xCF, 0x11, 0xE0, 0xA1, 0xB1, 0x1A, 0xE1]) || sw(asc('{\\rtf'));
  if (ext === '.docx' || ext === '.xlsx' || ext === '.pptx') return sw([0x50, 0x4B, 0x03, 0x04]);
  if (ext === '.xls' || ext === '.ppt') return sw([0xD0, 0xCF, 0x11, 0xE0, 0xA1, 0xB1, 0x1A, 0xE1]);
  if (ext === '.csv' || ext === '.txt') return !b.subarray(0, 512).includes(0);
  if (ext === '.jpg' || ext === '.jpeg') return sw([0xFF, 0xD8, 0xFF]);
  if (ext === '.png') return sw([0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A]);
  if (ext === '.tif' || ext === '.tiff') return sw([0x49, 0x49, 0x2A, 0x00]) || sw([0x4D, 0x4D, 0x00, 0x2A]);
  return false;
}
const b64Of = (blob: Blob) => new Promise<string>((res, rej) => {
  const fr = new FileReader();
  fr.onload = () => res(String(fr.result).replace(/^data:[^,]*,/, ''));
  fr.onerror = () => rej(fr.error || new Error('read failed'));
  fr.readAsDataURL(blob);
});
function bytesOfB64(s: string): Uint8Array {
  const bin = atob(s.trim());
  const out = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
  return out;
}
/** An asset upload refused by the platform: message "storage 500 <code> …" (lib/api.ts humanError), `storageCode` the
 *  platform's code (assets.d.ts: quota_or_state, too_large, rate_limited …). */
export class StorageFail extends Error {
  constructor(public storageCode: string, detail: string) {
    super(`storage 500 ${storageCode} ${detail}`.trim());
  }
}
const asStorageFail = (e: unknown) => {
  const x = (e || {}) as AssetErr;
  return new StorageFail(typeof x.code === 'string' && x.code ? x.code : 'upstream_error', String(x.message ?? '').slice(0, 200));
};
/** Size and asset count a blob takes once stored (one asset, or base64 parts: +33 %). */
function storedSize(size: number, ctype: string): { bytes: number; files: number } {
  if (ASSET_TYPES.includes(ctype) && size <= DIRECT_MAX) return { bytes: size, files: 1 };
  const n = Math.max(1, Math.ceil(size / PART_RAW));
  return { bytes: Math.ceil(size / 3) * 4, files: n };
}
/** Stores a blob: {asset_id} for an accepted type ≤ 19 MiB, else {asset_parts: [ids]} (base64 text/plain parts).
 *  A refusal throws StorageFail (the platform code kept); parts this call already uploaded are deleted first (no row
 *  points at them). */
export async function storeBlob(blob: Blob, ctype: string, onProgress?: (pct: number) => void): Promise<{ asset_id: string | null; asset_parts: string[] | null; storage_path: string }> {
  const assets = await cap('assets');
  if (!assets) return fail(503, 'storage_unavailable', { reason: NO_ASSETS });
  onProgress?.(1);
  if (ASSET_TYPES.includes(ctype) && blob.size <= DIRECT_MAX) {
    const r = await assets.upload(blob, { type: ctype }).catch((e: unknown) => { throw asStorageFail(e); });
    onProgress?.(100);
    return { asset_id: r.id, asset_parts: null, storage_path: `asset:${r.id}` };
  }
  const parts: string[] = [];
  const n = Math.max(1, Math.ceil(blob.size / PART_RAW));
  try {
    for (let i = 0; i < n; i++) {
      const text = await b64Of(blob.slice(i * PART_RAW, (i + 1) * PART_RAW));
      const r = await assets.upload(new Blob([text], { type: 'text/plain' }), { type: 'text/plain' }).catch((e: unknown) => { throw asStorageFail(e); });
      parts.push(r.id);
      onProgress?.(Math.round(((i + 1) / n) * 100));
    }
  } catch (e) {
    for (const id of parts) await assets.delete(id).catch(() => undefined);
    throw e;
  }
  return { asset_id: null, asset_parts: parts, storage_path: `asset-parts:${parts.length}` };
}

// ---------- archive: the repo keeps every file, the page's assets are a cache (README "Archive") ----------
const FETCH_WAIT_MS = 20 * 60 * 1000;
const FETCH_SLOW = 'फाइल अजून पानावर आलेली नाही. कृपया थोड्या वेळाने पुन्हा उघडावी, ही विनंती.';
const FETCH_FAILED = 'फाइल रेपोमधून आणता आली नाही. कृपया मालकांना कळवावे, ही विनंती.';
const STORAGE_FULL = "पानावरील फाइल-साठा भरला आहे. जुन्या फाइल रेपोमध्ये जतन आहेत; कृपया '🧹 जागा मोकळी करा' दाबावे किंवा थोड्या वेळाने पुन्हा प्रयत्न करावा, ही विनंती.";
const FREE_TARGET = 0.6;

/** Files being brought back from the repo right now (FetchBanner: useSyncExternalStore). */
export interface Fetching { id: number; name: string }
let fetching: readonly Fetching[] = [];
const fetchSubs = new Set<() => void>();
export const subscribeFetching = (f: () => void) => { fetchSubs.add(f); return () => void fetchSubs.delete(f); };
export const getFetching = () => fetching;
function setFetching(id: number, name: string, on: boolean) {
  fetching = on ? [...fetching.filter(x => x.id !== id), { id, name }] : fetching.filter(x => x.id !== id);
  fetchSubs.forEach(f => f());
}
/** Storage usage changed (upload, eviction): the meter re-reads. */
let storageTick = 0;
const storageSubs = new Set<() => void>();
export const subscribeStorage = (f: () => void) => { storageSubs.add(f); return () => void storageSubs.delete(f); };
export const getStorageTick = () => storageTick;
const bumpStorage = () => { storageTick++; storageSubs.forEach(f => f()); };

/** A case_files row whose bytes are only in the repo (evicted): no pointer, storage_path "repo:<path>". */
export const isRepoOnly = (r: Row) => !pointer(r) && /^repo:/.test(String(r.storage_path || ''));
const ptrKey = (r: Row) => { const p = pointer(r); return p ? p.id || p.parts!.join(',') : ''; };
const inflight = new Map<number, Promise<Row>>();
/** The row with a usable pointer. A repo-only row (or, with `stale`, an archived row whose asset is gone): write
 *  file_requests/<id> pending (a done / failed doc is overwritten; pending / processing kept), fire the worker and wait
 *  (onSnapshot) until the worker puts a new pointer on the row (≤ 20 min), or the request fails (its Marathi reason). */
function ensureCached(f: Row, stale = ''): Promise<Row> {
  if (pointer(f) && ptrKey(f) !== stale) return Promise.resolve(f);
  if (!(stale ? f.repo_sha256 : isRepoOnly(f))) return Promise.reject(new ApiError(404, 'sign 404'));
  const id = Number(f.id);
  let p = inflight.get(id);
  if (!p) {
    p = restoreFromRepo(f, stale).finally(() => inflight.delete(id));
    inflight.set(id, p);
  }
  return p;
}
async function restoreFromRepo(f: Row, stale: string): Promise<Row> {
  const db = await needDb();
  const id = Number(f.id), name = String(f.original_name || `file-${id}`);
  const ref = db.doc(`file_requests/${id}`);
  const cur = (await ref.get()).data();
  if (cur?.state !== 'pending' && cur?.state !== 'processing')
    await ref.set({ file_id: id, case_id: f.case_id ?? null, state: 'pending', requested_at: nowIso(), requested_by: await me(), done_at: null, reason: null });
  setFetching(id, name, true);
  try {
    const fire = await fireWorker();
    if (!fire.ok && !fire.unsure) fail(502, 'trigger_failed', { reason: fireFailText(fire.code), detail: fire.detail, code: fire.code });
    return await new Promise<Row>((res, rej) => {
      let over = false;
      const subs: (() => void)[] = [];
      const end = (fn: () => void) => {
        if (over) return;
        over = true;
        clearTimeout(t);
        subs.forEach(u => u());
        fn();
      };
      const t = setTimeout(() => end(() => rej(new ApiError(504, 'fetch_slow', { error: 'fetch_slow', reason: FETCH_SLOW }))), FETCH_WAIT_MS);
      const onErr = (e: DbErr) => end(() => rej(new ApiError(503, e.code, { error: e.code, reason: e.message })));
      subs.push(db.doc(`case_files/${id}`).onSnapshot(s => {
        const r = s.data();
        if (r && pointer(r) && ptrKey(r) !== stale) end(() => res({ ...r, id }));
      }, onErr));
      subs.push(ref.onSnapshot(s => {
        const x = s.data();
        if (x?.state === 'failed') end(() => rej(new ApiError(502, 'fetch_failed', { error: 'fetch_failed', reason: typeof x.reason === 'string' && x.reason ? x.reason : FETCH_FAILED })));
      }, onErr));
      if (over) subs.forEach(u => u()); // ended inside a subscribe call
    });
  } finally {
    setFetching(id, name, false);
  }
}
/** fn(row) with the row on the page; a 404 of an archived row's asset (deleted elsewhere) fetches it from the repo once. */
async function withFile<T>(id: number, fn: (f: Row) => Promise<T>): Promise<T> {
  const row = await getRow('case_files', id);
  if (!row) return bad('not found', 404);
  const f = await ensureCached(row);
  try {
    return await fn(f);
  } catch (e) {
    if (!(e instanceof ApiError && e.status === 404 && f.repo_sha256)) throw e;
    return fn(await ensureCached(f, ptrKey(f)));
  }
}

/** Usage of the page's asset store (null: no `assets` capability in this view, or the runtime has no list()). */
export async function getStorageUsage(): Promise<{ bytes: number; maxBytes: number; files: number; maxFiles: number; pct: number } | null> {
  const assets = await cap('assets');
  if (!assets) return null;
  try {
    const { usage: u } = await assets.list();
    return { bytes: u.bytes, maxBytes: u.maxBytes, files: u.files, maxFiles: u.maxFiles, pct: u.maxBytes ? Math.round((u.bytes * 1000) / u.maxBytes) / 10 : 0 };
  } catch {
    return null;
  }
}
export interface Freed { freed_bytes: number; evicted: number; skipped_busy: number; usage: Awaited<ReturnType<typeof getStorageUsage>> }
let freeing: Promise<Freed> | null = null;
/** Only from a deliberate user action (the "जागा मोकळी करा" button, or an upload refused for quota) — never on load.
 *  Evicts archived rows (repo_sha256 set), biggest first (restored in the last 24 h last, ties oldest), skipping cases with a queued / running
 *  run, until usage ≤ targetRatio (bytes and files), or — with needBytes — until that much fits. Per row: the row update
 *  FIRST (pointer → "repo:<path>"), then assets.delete of each old id, then activity file_evicted {file_id, bytes}. */
export function freeSpace(o: { needBytes?: number; needFiles?: number; targetRatio?: number } = {}): Promise<Freed> {
  if (!freeing) freeing = freeSpaceRun(o).finally(() => { freeing = null; bumpStorage(); });
  return freeing;
}
async function freeSpaceRun({ needBytes, needFiles = 1, targetRatio = FREE_TARGET }: { needBytes?: number; needFiles?: number; targetRatio?: number }): Promise<Freed> {
  const assets = await cap('assets');
  if (!assets) return fail(503, 'storage_unavailable', { reason: NO_ASSETS });
  const listed = await assets.list().catch((e: unknown) => { throw asStorageFail(e); });
  const size = new Map(listed.assets.map(a => [a.id, a.sizeBytes]));
  let { bytes, files } = listed.usage;
  const { maxBytes, maxFiles } = listed.usage;
  const enough = () => (bytes <= targetRatio * maxBytes && files <= targetRatio * maxFiles)
    || (needBytes != null && bytes + needBytes <= maxBytes && files + needFiles <= maxFiles);
  const out: Freed = { freed_bytes: 0, evicted: 0, skipped_busy: 0, usage: null };
  if (!enough()) {
    const busy = new Set((await listRows('runs')).filter(r => r.state === 'queued' || r.state === 'running').map(r => Number(r.case_id)));
    // Biggest stored files first (a press frees most space in its first seconds, Abhi 11.12.2026), files brought back
    // from the repo in the last 24 h last, ties oldest first.
    const when = (r: Row) => String(r.cached_at || r.created_at || '');
    const stored = (r: Row) => { const p = pointer(r); return p ? (p.parts || [p.id!]).reduce((s, id) => s + (size.get(id) ?? 0), 0) : 0; };
    const fresh = (r: Row) => (r.cached_at && Date.now() - Date.parse(String(r.cached_at)) < 864e5 ? 1 : 0);
    const rows = (await listRows('case_files')).filter(r => r.repo_sha256 && pointer(r))
      .sort((a, b) => fresh(a) - fresh(b) || stored(b) - stored(a) || when(a).localeCompare(when(b)));
    const db = await needDb();
    for (const r0 of rows) {
      if (enough()) break;
      if (busy.has(Number(r0.case_id))) { out.skipped_busy++; continue; }
      const r = await getRow('case_files', r0.id); // fresh: a worker restore may have changed the pointer
      const repo = r && (typeof r.repo_path === 'string' && r.repo_path ? r.repo_path : Array.isArray(r.repo_parts) && r.repo_parts.length ? String(r.repo_parts[0]) : '');
      const p = r && pointer(r);
      if (!r || !r.repo_sha256 || !p || !repo) continue;
      const ids = p.parts || [p.id!];
      await db.doc(`case_files/${r.id}`).update({ asset_id: null, asset_parts: null, storage_path: `repo:${repo}`, evicted_at: nowIso() });
      let freed = 0, gone = 0;
      for (const id of ids) {
        const d = await assets.delete(id).catch(() => null); // not_uploader / transient: the asset stays (an orphan)
        if (d?.deleted) { freed += size.get(id) ?? 0; gone++; }
      }
      bytes -= freed;
      files -= gone;
      out.freed_bytes += freed;
      out.evicted++;
      await log(r.case_id, 'file_evicted', { file_id: Number(r.id), bytes: freed });
    }
  }
  out.usage = await getStorageUsage();
  return out;
}
async function partsBytes(ids: string[]): Promise<Uint8Array> {
  const chunks: Uint8Array[] = [];
  for (const id of ids) {
    const r = await fetch(`/_blob/${id}`);
    if (!r.ok) throw new ApiError(r.status, `sign ${r.status}`);
    chunks.push(bytesOfB64(await r.text()));
  }
  const out = new Uint8Array(chunks.reduce((s, c) => s + c.length, 0));
  let at = 0;
  for (const c of chunks) { out.set(c, at); at += c.length; }
  return out;
}
/** Pointer of a stored file: one asset id, or the list of base64 parts. storage_path "asset:<id>" is enough on its own. */
function pointer(r: Row): { id?: string; parts?: string[] } | null {
  if (Array.isArray(r.asset_parts) && r.asset_parts.length) return { parts: r.asset_parts.map(String) };
  if (typeof r.asset_id === 'string' && r.asset_id) return { id: r.asset_id };
  const m = /^asset:([A-Za-z0-9]+)$/.exec(String(r.storage_path || ''));
  return m ? { id: m[1] } : null;
}
const ctypeOfName = (name: string) => UPLOAD_TYPES[(/\.[A-Za-z0-9]{1,8}$/.exec(name) || [''])[0].toLowerCase()] || 'application/octet-stream';
const objectUrls = new Map<string, { url: string; ref: string }>();
/** Cached object URL of joined parts; a changed pointer (new parts) revokes the old URL (A-L5). */
async function partsUrl(key: string, parts: string[], type: string): Promise<string> {
  const ref = parts.join(',');
  const cur = objectUrls.get(key);
  if (cur && cur.ref === ref) return cur.url;
  const url = URL.createObjectURL(new Blob([await partsBytes(parts)], { type }));
  if (cur) URL.revokeObjectURL(cur.url);
  objectUrls.set(key, { url, ref });
  return url;
}

/** storeBlob with room made first: a usage pre-check that shows the file will not fit, or a `quota_or_state` refusal,
 *  frees space for it (archived files only) and retries once; still refused → 507 storage_full (Marathi reason). */
async function storeWithRoom(file: Blob, ctype: string, onProgress?: (pct: number) => void) {
  const need = storedSize(file.size, ctype);
  const u = await getStorageUsage();
  if (u && (u.bytes + need.bytes > u.maxBytes || u.files + need.files > u.maxFiles))
    await freeSpace({ needBytes: need.bytes, needFiles: need.files }).catch(() => undefined);
  for (let attempt = 0; ; attempt++) {
    try {
      return await storeBlob(file, ctype, onProgress);
    } catch (e) {
      if (!(e instanceof StorageFail && e.storageCode === 'quota_or_state')) throw e;
      if (attempt > 0) return fail(507, 'storage_full', { reason: STORAGE_FULL, detail: e.message });
      const fr = await freeSpace({ needBytes: need.bytes, needFiles: need.files }).catch(() => null);
      if (!fr || !fr.evicted) return fail(507, 'storage_full', { reason: STORAGE_FULL, detail: e.message });
    }
  }
}

export const artifactUpload = guard(artifactUploadRaw);
async function artifactUploadRaw(caseId: number, kind: string, file: File, onProgress?: (pct: number) => void): Promise<{ id: number }> {
  const name = file.name;
  if (!caseId || !FILE_KINDS.includes(kind) || !name || /[\\/]/.test(name)) bad('case_id, kind, x-file-name required');
  if (file.size > MAX_UPLOAD) bad(`file over ${UPLOAD_MAX_MB} MB`, 413);
  const ext = (/\.[A-Za-z0-9]{1,8}$/.exec(name) || [''])[0].toLowerCase();
  const ctype = UPLOAD_TYPES[ext];
  const c = await caseRow(caseId);
  if (!c) return bad('case not found', 404);
  const office = c.work_type === OFFICE_WORK_TYPE;
  const badType = office ? BAD_OFFICE_FILE_TYPE : BAD_FILE_TYPE;
  if (!ctype || (!office && OFFICE_ONLY_EXT.includes(ext))) bad(badType);
  if (office ? !OFFICE_INPUT_KINDS.includes(kind) : kind === 'template') bad('kind not allowed for this case');
  if (!magicOk(ext, new Uint8Array(await file.slice(0, 1024).arrayBuffer()))) bad(badType);
  const stored = await storeWithRoom(file, ctype, onProgress);
  bumpStorage();
  const prev = (await listRows('case_files')).filter(f => Number(f.case_id) === caseId && f.kind === kind && f.original_name === name);
  const version = prev.length ? Math.max(...prev.map(f => Number(f.version) || 0)) + 1 : 1;
  const f = await insertRow('case_files', { case_id: caseId, kind, original_name: name, version, uploaded_by: await me(),
    ...stored, content_type: ctype, size_bytes: file.size });
  await log(caseId, 'file_uploaded', { kind, name, version });
  let letter_updated: unknown = null, pending_letters = 0;
  if (kind === 'reply') {
    if (c.stage === CLOSED_STAGE) await log(caseId, 'reply_on_closed_case', { name, version });
    else await setStage(c, 'माहिती प्राप्त');
    const pend = (await listRows('letters')).filter(l => Number(l.case_id) === caseId && l.sent_date != null && l.reply_received_date == null);
    pending_letters = pend.length;
    if (pend.length === 1) {
      const today = istToday();
      await patchRow('letters', pend[0], { reply_received_date: today, status: 'उत्तर प्राप्त' });
      letter_updated = pend[0].id;
      await log(caseId, 'letter_reply_received', { letter_id: letter_updated, date: today });
    }
  }
  onProgress?.(100);
  return { ...f, letter_updated, pending_letters } as unknown as { id: number };
}

/** {url, name} of a case file: "/_blob/<id>" for one asset; an object URL of the joined parts otherwise. */
export const artifactFileUrl = guard(artifactFileUrlRaw);
async function artifactFileUrlRaw(id: number): Promise<{ url: string; name: string }> {
  return withFile(id, async f => {
    const name = String(f.original_name || `file-${id}`);
    const p = pointer(f);
    if (!p) throw new ApiError(404, 'sign 404');
    if (p.id) return { url: `/_blob/${p.id}`, name };
    return { url: await partsUrl(`f${id}`, p.parts!, String(f.content_type || ctypeOfName(name))), name };
  });
}
export const artifactFileBytes = guard(artifactFileBytesRaw);
async function artifactFileBytesRaw(id: number): Promise<{ data: ArrayBuffer; name: string }> {
  return withFile(id, async f => {
    const name = String(f.original_name || `file-${id}`);
    const p = pointer(f);
    if (!p) throw new ApiError(404, 'sign 404');
    if (p.parts) { const b = await partsBytes(p.parts); return { data: b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength) as ArrayBuffer, name }; }
    const r = await fetch(`/_blob/${p.id}`);
    if (!r.ok) throw new ApiError(r.status, `sign ${r.status}`);
    return { data: await r.arrayBuffer(), name };
  });
}
/** Save a blob under `name` through the `downloads` capability (viewer confirms); a plain link when the capability
 *  is absent or refuses the file (e.g. .tif). declined = nothing; rate_limited (a save prompt already open) →
 *  ApiError 429 with a short Marathi reason (A-L4). */
export async function artifactSaveFile(name: string, blob: Blob): Promise<void> {
  const dl = await cap('downloads');
  if (dl) {
    try {
      await dl.save({ filename: name, data: blob });
      return;
    } catch (e) {
      const code = (e as { code?: string })?.code;
      if (code === 'declined') return;
      if (code === 'rate_limited') fail(429, 'download_busy', { reason: DL_BUSY });
    }
  }
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = name;
  a.rel = 'noopener';
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 60_000);
}
/** Save a case file with its original name (artifactSaveFile). */
export async function artifactDownload(id: number): Promise<void> {
  const { data, name } = await artifactFileBytes(id);
  await artifactSaveFile(name, new Blob([data], { type: ctypeOfName(name) }));
}

// ---------- GR library ----------
type GrStatus = 'pending' | 'processing' | 'done';
/** Write gr_requests/<key> pending (new, failed, done, or processing older than 30 min re-opened) and fire the worker.
 *  Callers check first that the GR file is not on the page, so an old `done` request is re-opened (a GR whose file was
 *  removed after a done request can be fetched again). */
async function grRequest(key: string, path: unknown, file: unknown, code: string | null): Promise<{ status: GrStatus; fired: boolean; fire: Fire | null }> {
  const db = await needDb();
  const ref = db.doc(`gr_requests/${key}`);
  const cur = (await ref.get()).data();
  const since = Date.parse(String(cur?.processing_at ?? cur?.at ?? ''));
  const live = cur?.status === 'pending' || (cur?.status === 'processing' && Number.isFinite(since) && Date.now() - since < GR_STALE_MS);
  let status: GrStatus = cur?.status === 'processing' && live ? 'processing' : 'pending';
  if (!live) {
    await ref.set({ key, code: code ?? cur?.code ?? null, path: path ?? cur?.path ?? null, file: file ?? cur?.file ?? null, status: 'pending', at: nowIso(), by: await me(),
      ...(cur ? { reopened_from: String(cur.status ?? '') } : {}) });
    status = 'pending';
  }
  const fire = await fireWorker();
  return { status, fired: fire.ok || fire.unsure, fire };
}
const grReply = (r: { status: GrStatus; fired: boolean; fire: Fire | null }) =>
  ({ status: r.status, fired: r.fired, ...(r.fire && !r.fired ? { reason: fireFailText(r.fire.code), code: r.fire.code } : {}) });
/** GR row + key for a code or key from the library. */
async function grLookup(codeOrKey: string) {
  const [rows, files] = await Promise.all([listRows('gr_library'), grFiles()]);
  const row = rows.find(r => String(r.code) === codeOrKey) || rows.find(r => String(r.key) === codeOrKey) || null;
  return { row, files, key: String(row?.key || codeOrKey) };
}
/** POST /api/gr/request {code} | {key} → {status, fired, reason?}. */
async function grRequestApi(b: Row) {
  const raw = String(b.code ?? b.key ?? '').trim();
  if (b.code != null && !/^\d{16,20}$/.test(raw)) bad(GR_BAD_CODE);
  if (!/^[A-Za-z0-9_-]{1,64}$/.test(raw)) bad(GR_BAD_CODE);
  const { row, files, key } = await grLookup(raw);
  if (fileOfGr(files.get(key)) || (row && pointer(row))) return { status: 'done' as const, fired: false };
  const code = /^\d{16,20}$/.test(raw) ? raw : row && /^\d{16,20}$/.test(String(row.code)) ? String(row.code) : null;
  return grReply(await grRequest(key, row?.path, row?.file, code));
}
/** GET /api/gr/requests → [{key, code, status, at, reply}], newest first. */
async function grRequests() {
  const db = await needDb();
  const snap = await db.collection('gr_requests').get();
  return snap.docs.map(d => { const x = d.data() || {}; return { key: String(x.key ?? d.id), code: x.code ?? null, status: String(x.status ?? 'pending'), at: x.at ?? null, reply: x.reply ?? null }; })
    .sort((a, c) => String(c.at ?? '').localeCompare(String(a.at ?? '')));
}
function fileOfGr(f: GrFile | undefined): { id?: string; parts?: string[] } | null {
  if (!f || !f.ref) return null;
  return Array.isArray(f.ref) ? { parts: f.ref.map(String) } : { id: String(f.ref) };
}
async function grUrl(code: string) {
  const { row, files, key } = await grLookup(code);
  const p = fileOfGr(files.get(key)) || (row ? pointer(row) : null);
  if (p?.id) return { url: `/_blob/${p.id}` };
  if (p?.parts) return { url: await partsUrl(`g${key}`, p.parts, 'application/pdf') };
  const r = await grRequest(key, row?.path, row?.file, /^\d{16,20}$/.test(code) ? code : null);
  return fail(409, 'gr_requested', { reason: GR_REQUESTED, status: r.status, fired: r.fired, ...(r.fire && !r.fired ? { detail: r.fire.detail, code: r.fire.code } : {}) });
}
async function addGr(b: Row) {
  const code = String(b.code ?? '');
  if (!/^\d{16,20}$/.test(code)) bad(GR_BAD_CODE);
  const [rows, files] = await Promise.all([listRows('gr_library'), grFiles()]);
  const row = rows.find(r => String(r.code) === code);
  if (row && (grStoragePath(files.get(String(row.key || code))) || pointer(row))) return { ok: true, code, source_url: row.source_url ?? null };
  const r = await grRequest(String(row?.key || code), row?.path, row?.file, code);
  return fail(409, 'gr_requested', { reason: GR_REQUESTED, status: r.status, fired: r.fired, ...(r.fire && !r.fired ? { detail: r.fire.detail, code: r.fire.code } : {}) });
}

// ---------- register search over meta/register_index {asset} → [{path, title, text}] ----------
interface RegDoc { path: string; title?: string; text: string }
let regIdx: Promise<RegDoc[] | null> | null = null;
function registerIndex(): Promise<RegDoc[] | null> {
  if (!regIdx) {
    regIdx = (async () => {
      const db = await needDb();
      const asset = (await db.doc('meta/register_index').get()).data()?.asset;
      if (typeof asset !== 'string' || !asset) return null;
      const r = await fetch(`/_blob/${asset}`);
      if (!r.ok) throw new Error(`search ${r.status}`);
      const j = (await r.json()) as unknown;
      return Array.isArray(j) ? (j as RegDoc[]).filter(d => d && typeof d.text === 'string') : [];
    })();
    regIdx.then(v => { if (v === null) regIdx = null; }, () => { regIdx = null; });
  }
  return regIdx;
}
const searchTerms = (q: string) => q.slice(0, 100).split(/\s+/).filter(t => t && !/[A-Za-z_]+:/.test(t)).map(t => t.toLowerCase());
const stripHash = (t: string) => t.replace(/^#+\s*/, '').trim();
/** Offset where a file's body starts: after a YAML front matter `---…---` at the start and a first `# ` title line
 *  equal to the title (E-F10: snippets never show the file header). */
export function bodyStart(text: string, title?: string): number {
  let at = 0;
  const fm = /^---[ \t]*\r?\n[\s\S]*?\r?\n---[ \t]*(\r?\n|$)/.exec(text);
  if (fm) at = fm[0].length;
  while (at < text.length && /\s/.test(text[at])) at++;
  const nl = text.indexOf('\n', at);
  const line = text.slice(at, nl < 0 ? text.length : nl).trim();
  if (/^# /.test(line) && (!title || stripHash(line) === stripHash(title))) at = nl < 0 ? text.length : nl + 1;
  return at;
}
/** Every term must occur (case-insensitive); score = occurrences; ≤ 2 fragments (the lines around a hit, never the
 *  file header); ≤ 15 hits. */
export function searchDocs(docs: RegDoc[], q: string) {
  const terms = searchTerms(q);
  if (!terms.length) return [];
  const hits: { path: string; title?: string; frags: string[]; score: number }[] = [];
  for (const d of docs) {
    const low = d.text.toLowerCase();
    if (!terms.every(t => low.includes(t))) continue;
    let score = 0;
    for (const t of terms) for (let i = low.indexOf(t); i >= 0; i = low.indexOf(t, i + t.length)) score++;
    const frags: string[] = [];
    const head = bodyStart(d.text, d.title);
    let from = head;
    while (frags.length < 2) {
      let at = -1;
      for (const t of terms) { const i = low.indexOf(t, from); if (i >= 0 && (at < 0 || i < at)) at = i; }
      if (at < 0) break;
      const s = Math.max(head, d.text.lastIndexOf('\n', Math.max(0, at - 120)) + 1);
      let e = d.text.indexOf('\n', Math.min(d.text.length, at + 200));
      if (e < 0) e = d.text.length;
      frags.push(d.text.slice(s, Math.min(e, s + 600)));
      from = e + 1;
    }
    hits.push({ path: d.path, title: d.title, frags, score });
  }
  return hits.sort((a, b) => b.score - a.score).slice(0, 15).map(({ score: _s, ...h }) => h);
}
async function search(q: string) {
  if (!searchTerms(q).length) return []; // A-L7: an empty query needs no index
  const docs = await registerIndex();
  if (!docs) fail(503, 'search_unavailable', { reason: SEARCH_MISSING });
  return searchDocs(docs!, q);
}

// ---------- router ----------
export async function artifactApi<T>(path: string, opt: { method?: string; body?: unknown } = {}): Promise<T> {
  const M = (opt.method || (opt.body !== undefined ? 'POST' : 'GET')).toUpperCase();
  const u = new URL(path, 'https://artifact.local');
  const p = u.pathname;
  const b = (opt.body ?? {}) as Row;
  let m: RegExpExecArray | null;
  const out = await (async (): Promise<unknown> => {
    if ((m = /^\/api\/run\/(\d+)\/fire$/.exec(p)) && M === 'POST') return fireRun(Number(m[1]));
    if (p === '/api/gr/request' && M === 'POST') return grRequestApi(b);
    if (p === '/api/gr/requests' && M === 'GET') return grRequests();
    if (p === '/api/storage' && M === 'GET') return getStorageUsage();
    if (p === '/api/storage/free' && M === 'POST') return freeSpace({ targetRatio: FREE_TARGET });
    if (p === '/api/public-config') return { configured: true, supabase_url: 'artifact:', supabase_anon_key: 'artifact' };
    if (p === '/api/setup') return M === 'GET' ? { configured: true } : bad('already configured', 409);
    if (p === '/api/me') return M === 'PATCH' ? patchMe(opt.body) : getMe();
    if (p === '/api/spend' && M === 'GET') return spend();
    if (p === '/api/runs/sweep' && M === 'POST') return { ok: true, failed: [], dispatched: null };
    if (p === '/api/settings') return M === 'GET' ? {} : { ok: true };
    if (p === '/api/members' && M === 'POST') return fail(409, 'members_artifact', { reason: MEMBERS_HERE });
    if (p === '/api/cases' && M === 'POST') return createCase(b);
    if ((m = /^\/api\/cases\/(\d+)$/.exec(p)) && M === 'PATCH') return updateCase(Number(m[1]), opt.body);
    if (p === '/api/run' && M === 'POST') return startRun(b);
    if (p === '/api/edit' && M === 'POST') return startEdit(opt.body);
    if ((m = /^\/api\/files\/(\d+)$/.exec(p)) && M === 'GET') return artifactFileUrl(Number(m[1]));
    if (p === '/api/gr' && M === 'POST') return addGr(b);
    if ((m = /^\/api\/gr\/([A-Za-z0-9_-]{1,64})$/.exec(p)) && M === 'GET') return grUrl(m[1]);
    if (p === '/api/search' && M === 'GET') return search(u.searchParams.get('q') || '');
    if (p === '/api/letters' && M === 'POST') return createLetter(b);
    if ((m = /^\/api\/letters\/(\d+)$/.exec(p)) && M === 'PATCH') return updateLetter(Number(m[1]), b);
    return bad('not found', 404);
  })().catch((e: unknown) => { throw asApi(e); });
  return out as T;
}
