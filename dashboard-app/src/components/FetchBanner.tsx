// Archive UI (artifact build; lib/artifact/README.md "Archive"): files brought back from the repo, the page's
// file-store meter + "जागा मोकळी करा", and the "रेपोत" badge of a file that is only in the repo.
import { useCallback, useEffect, useState, useSyncExternalStore } from 'react';
import { api, humanError } from '../lib/api';
import { getFetching, getStorageTick, subscribeFetching, subscribeStorage, type Freed } from '../lib/artifact/api';
import { Chip, Spinner } from './ui';
import { useToast } from './Toast';

const MB = 1024 * 1024;
const mb = (b: number) => Math.round(b / MB);
export interface Usage { bytes: number; maxBytes: number; files: number; maxFiles: number; pct: number }

/** "⏳ रेपोतून आणत आहे… <name>" while a file is being brought back (opening / downloading it waits for it). */
export function FetchBanner() {
  const list = useSyncExternalStore(subscribeFetching, getFetching);
  if (!list.length) return null;
  return (
    <div className="no-print mb-4 flex flex-wrap items-center gap-x-3 gap-y-1 rounded-xl border border-amber-200 bg-amber-50 px-4 py-2.5 text-amber-900 dark:border-amber-900 dark:bg-amber-900/30 dark:text-amber-100" role="status">
      <Spinner className="h-4 w-4" />
      <span className="font-bold">⏳ रेपोतून आणत आहे…</span>
      <span className="min-w-0 break-all text-sm">{list.map(x => x.name).join(', ')}</span>
      <span className="w-full text-xs text-amber-800 dark:text-amber-200">साधारण काही मिनिटे; फाइल आल्यावर आपोआप उघडेल.</span>
    </div>
  );
}

/** Small "🗄 रेपोत" chip of a file that is only in the repo (opening it fetches it automatically). */
export function RepoBadge({ f }: { f: { storage_path?: string | null } }) {
  if (!/^repo:/.test(String(f.storage_path || ''))) return null;
  return <Chip tone="slate" title="ही फाइल रेपोमध्ये जतन आहे; उघडल्यावर आपोआप पानावर आणली जाईल">🗄 रेपोत</Chip>;
}

/** Page file-store usage (null: not shown — read-only viewer, or the runtime cannot list). Re-read after an upload or
 *  an eviction (storage tick). */
export function useStorage(enabled: boolean): Usage | null {
  const tick = useSyncExternalStore(subscribeStorage, getStorageTick);
  const [u, setU] = useState<Usage | null>(null);
  useEffect(() => {
    if (!enabled) return;
    let live = true;
    api<Usage | null>('/api/storage').then(x => { if (live) setU(x); }, () => undefined);
    return () => { live = false; };
  }, [enabled, tick]);
  return enabled ? u : null;
}

const tone = (pct: number) => (pct > 90 ? 'red' : pct >= 70 ? 'amber' : 'green');
const BAR: Record<string, string> = { green: 'bg-green-600', amber: 'bg-amber-500', red: 'bg-red-600' };

/** "फाइल-साठा 812 / 1024 MB (79%)" + a bar: green < 70 %, amber 70-90 %, red > 90 %. */
export function StorageMeter({ u, className = '' }: { u: Usage; className?: string }) {
  const t = tone(u.pct);
  return (
    <div className={className} title={`${u.files} / ${u.maxFiles} फाइल`}>
      <div className="flex flex-wrap items-baseline justify-between gap-x-2 text-sm">
        <span className="font-semibold">फाइल-साठा</span>
        <span className="tabular-nums"><b>{mb(u.bytes)}</b> / {mb(u.maxBytes)} MB <span className={t === 'green' ? 'text-green-700 dark:text-green-400' : t === 'amber' ? 'text-amber-700 dark:text-amber-400' : 'text-red-700 dark:text-red-400'}>({Math.round(u.pct)}%)</span></span>
      </div>
      <div className="mt-1 h-2 w-full overflow-hidden rounded-full bg-slate-200 dark:bg-navy-800" role="meter" aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.round(u.pct)} aria-label="फाइल-साठा वापर">
        <div className={`h-full ${BAR[t]}`} style={{ width: `${Math.min(100, Math.max(1, u.pct))}%` }} />
      </div>
    </div>
  );
}

/** "🧹 जागा मोकळी करा": evicts archived files (they stay in the repo) down to 60 %; toast with the MB freed. */
export function FreeSpaceButton({ className = 'btn-ghost' }: { className?: string }) {
  const toast = useToast();
  const [busy, setBusy] = useState(false);
  const run = useCallback(async () => {
    setBusy(true);
    try {
      const r = await api<Freed>('/api/storage/free', { method: 'POST', body: {} });
      if (r.evicted) toast(`✓ ${mb(r.freed_bytes)} MB मोकळे झाले (${r.evicted} फाइल रेपोत; उघडल्यावर आपोआप परत येतील)`, 'ok');
      else toast(r.skipped_busy
        ? 'काही फाइलच्या प्रकरणांची प्रक्रिया चालू आहे; ती पूर्ण झाल्यावर पुन्हा प्रयत्न करावा, ही विनंती.'
        : 'मोकळी करता येईल अशी फाइल नाही — फाइल अजून रेपोमध्ये जतन व्हायच्या आहेत. कृपया थोड्या वेळाने पुन्हा प्रयत्न करावा, ही विनंती.', 'info');
    } catch (e) {
      toast(humanError(e), 'err');
    } finally {
      setBusy(false);
    }
  }, [toast]);
  return (
    <button type="button" className={className} disabled={busy} onClick={() => void run()}>
      {busy ? <Spinner className="h-4 w-4" /> : <span aria-hidden="true">🧹</span>} जागा मोकळी करा
    </button>
  );
}

/** ≥ 85 %: the warning banner with the button (every width; the phone has no sidebar meter). */
export function StorageBanner({ u }: { u: Usage | null }) {
  if (!u || u.pct < 85) return null;
  return (
    <div className={`no-print mb-4 flex flex-wrap items-center gap-x-3 gap-y-2 rounded-xl border px-4 py-2.5 ${u.pct > 90 ? 'border-red-200 bg-red-50 text-red-900 dark:border-red-900 dark:bg-red-900/30 dark:text-red-100' : 'border-amber-200 bg-amber-50 text-amber-900 dark:border-amber-900 dark:bg-amber-900/30 dark:text-amber-100'}`} role="status">
      <span className="font-bold tabular-nums">⚠ फाइल-साठा {Math.round(u.pct)}% भरला ({mb(u.bytes)} / {mb(u.maxBytes)} MB)</span>
      <span className="text-sm">रेपोत जतन झालेल्या जुन्या फाइल पानावरून काढता येतील.</span>
      <FreeSpaceButton className="btn-primary min-h-tap" />
    </div>
  );
}
