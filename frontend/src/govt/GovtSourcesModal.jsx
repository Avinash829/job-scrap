/**
 * Government Sources Registry & Manual Scrape Control modal.
 */
import { useEffect, useState } from "react";

const STATUS_CLS = {
    ok: "bg-emerald-500/15 text-emerald-300 ring-emerald-500/30",
    empty: "bg-zinc-800 text-zinc-300 ring-zinc-700",
    blocked_captcha: "bg-amber-500/15 text-amber-300 ring-amber-500/30",
    blocked_robots: "bg-amber-500/15 text-amber-300 ring-amber-500/30",
    inaccessible: "bg-red-500/15 text-red-300 ring-red-500/30",
    error: "bg-red-500/15 text-red-300 ring-red-500/30",
    never: "bg-zinc-900 text-zinc-500 ring-zinc-800",
};

export default function GovtSourcesModal({
    sources = [],
    schedule = {},
    origin,
    onTriggerScrape,
    onClose,
}) {
    const [busyId, setBusyId] = useState(null);
    const [msg, setMsg] = useState("");

    useEffect(() => {
        const onKey = (e) => e.key === "Escape" && onClose();
        const prev = document.body.style.overflow;
        document.body.style.overflow = "hidden";
        window.addEventListener("keydown", onKey);
        return () => {
            document.body.style.overflow = prev;
            window.removeEventListener("keydown", onKey);
        };
    }, [onClose]);

    const run = async (sourceId = null) => {
        setBusyId(sourceId || "__all__");
        setMsg("");
        try {
            const res = await onTriggerScrape(sourceId);
            setMsg(
                res.started
                    ? `Scrape started for ${res.target}. Refresh in a few seconds.`
                    : res.message || "Already running."
            );
        } catch (err) {
            setMsg(`Manual scrape unavailable (${err.message}). Scheduled cron runs daily at ${schedule.daily_time_ist || "07:00"} IST.`);
        } finally {
            setBusyId(null);
        }
    };

    return (
        <div
            className="fixed inset-0 z-50 flex items-end justify-center bg-black/75 p-0 backdrop-blur-[1px] sm:items-center sm:p-4"
            role="dialog"
            aria-modal="true"
        >
            <div className="flex h-[100dvh] w-full max-w-4xl flex-col border border-zinc-800 bg-zinc-950 shadow-2xl sm:h-auto sm:max-h-[90vh] sm:rounded-2xl">
                <div className="flex shrink-0 flex-wrap items-center justify-between gap-3 border-b border-zinc-800 px-4 py-3.5 sm:px-5">
                    <div>
                        <h2 className="text-sm font-semibold text-zinc-100">
                            Government Recruitment Sources ({sources.length})
                        </h2>
                        <p className="text-xs text-zinc-500">
                            Daily schedule: {schedule.daily_time_ist || "07:00"} AM IST · Mode: {origin}
                        </p>
                    </div>
                    <div className="flex items-center gap-2">
                        <button
                            type="button"
                            disabled={busyId !== null}
                            onClick={() => run(null)}
                            className="rounded-lg bg-emerald-500 px-3 py-1.5 text-xs font-semibold text-zinc-950 hover:bg-emerald-400 disabled:opacity-50"
                        >
                            {busyId === "__all__" ? "Starting..." : "Scrape All Enabled"}
                        </button>
                        <button
                            type="button"
                            onClick={onClose}
                            className="rounded-lg bg-zinc-900 px-3 py-1.5 text-xs text-zinc-300 ring-1 ring-inset ring-zinc-800 hover:bg-zinc-800"
                        >
                            Close
                        </button>
                    </div>
                </div>

                {msg && (
                    <div className="shrink-0 border-b border-zinc-800 bg-zinc-900/70 px-4 py-2 text-xs text-amber-200 sm:px-5">
                        {msg}
                    </div>
                )}

                <div className="min-h-0 flex-1 overflow-y-auto px-4 py-3 pb-[max(1rem,env(safe-area-inset-bottom))] sm:px-5">
                    {/* Mobile cards */}
                    <div className="space-y-2 md:hidden">
                        {sources.map((s) => (
                            <div
                                key={s.id}
                                className="rounded-xl border border-zinc-800/80 bg-zinc-900/40 p-3"
                            >
                                <div className="flex items-start justify-between gap-2">
                                    <div className="min-w-0">
                                        <a
                                            href={s.recruitment_url}
                                            target="_blank"
                                            rel="noopener noreferrer"
                                            className="block truncate text-sm font-medium text-zinc-100 hover:underline"
                                        >
                                            {s.name}
                                        </a>
                                        <span className="text-[11px] text-zinc-500">{s.group}</span>
                                    </div>
                                    <button
                                        type="button"
                                        disabled={busyId !== null}
                                        onClick={() => run(s.id)}
                                        className="shrink-0 rounded-lg bg-zinc-900 px-2.5 py-1.5 text-xs font-medium text-zinc-200 ring-1 ring-inset ring-zinc-700 hover:bg-zinc-800 disabled:opacity-50"
                                    >
                                        {busyId === s.id ? "..." : "Scrape"}
                                    </button>
                                </div>
                                <div className="mt-2 flex flex-wrap items-center gap-2 text-xs">
                                    <span
                                        className={`inline-block rounded px-1.5 py-0.5 text-[10px] font-medium ring-1 ring-inset ${
                                            STATUS_CLS[s.last_status] || STATUS_CLS.never
                                        }`}
                                    >
                                        {s.last_status}
                                    </span>
                                    <span className="font-mono text-zinc-300">
                                        {s.vacancies_found} found
                                    </span>
                                </div>
                                <p className="mt-1.5 truncate text-[11px] text-zinc-500" title={s.error_message || ""}>
                                    {s.error_message ||
                                        (s.last_run_at
                                            ? `Updated ${new Date(s.last_run_at).toLocaleString("en-IN")}`
                                            : "Not yet scraped")}
                                </p>
                            </div>
                        ))}
                    </div>

                    {/* Desktop table */}
                    <table className="hidden w-full text-left text-xs md:table">
                        <thead className="border-b border-zinc-800 text-[11px] uppercase text-zinc-500">
                            <tr>
                                <th className="py-2 pr-3">Portal</th>
                                <th className="py-2 pr-3">Group</th>
                                <th className="py-2 pr-3">Status</th>
                                <th className="py-2 pr-3">Found</th>
                                <th className="py-2 pr-3">Last Run / Notes</th>
                                <th className="py-2 text-right">Action</th>
                            </tr>
                        </thead>
                        <tbody className="divide-y divide-zinc-800/70">
                            {sources.map((s) => (
                                <tr key={s.id} className="hover:bg-zinc-900/40">
                                    <td className="py-2 pr-3">
                                        <a
                                            href={s.recruitment_url}
                                            target="_blank"
                                            rel="noopener noreferrer"
                                            className="font-medium text-zinc-200 hover:underline"
                                        >
                                            {s.name}
                                        </a>
                                    </td>
                                    <td className="py-2 pr-3 text-zinc-400">{s.group}</td>
                                    <td className="py-2 pr-3">
                                        <span
                                            className={`inline-block rounded px-1.5 py-0.5 text-[10px] font-medium ring-1 ring-inset ${
                                                STATUS_CLS[s.last_status] || STATUS_CLS.never
                                            }`}
                                        >
                                            {s.last_status}
                                        </span>
                                    </td>
                                    <td className="py-2 pr-3 font-mono text-zinc-300">{s.vacancies_found}</td>
                                    <td className="max-w-xs truncate py-2 pr-3 text-zinc-500" title={s.error_message || ""}>
                                        {s.error_message ||
                                            (s.last_run_at
                                                ? new Date(s.last_run_at).toLocaleString("en-IN")
                                                : "Not yet scraped")}
                                    </td>
                                    <td className="py-2 text-right">
                                        <button
                                            type="button"
                                            disabled={busyId !== null}
                                            onClick={() => run(s.id)}
                                            className="rounded bg-zinc-900 px-2 py-1 text-[11px] text-zinc-300 ring-1 ring-inset ring-zinc-700 hover:bg-zinc-800 disabled:opacity-50"
                                        >
                                            {busyId === s.id ? "..." : "Scrape"}
                                        </button>
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    );
}
