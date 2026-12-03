/**
 * High-density Govt Vacancy list rows.
 */

const ELIG_BADGE = {
    eligible_now: [
        "Eligible now",
        "bg-emerald-500/15 text-emerald-200 ring-emerald-500/35",
    ],
    potentially_eligible: [
        "Potentially eligible",
        "bg-sky-500/15 text-sky-200 ring-sky-500/35",
    ],
    requires_verification: [
        "Requires verification",
        "bg-amber-500/15 text-amber-200 ring-amber-500/35",
    ],
    not_eligible: [
        "Not eligible",
        "bg-red-500/15 text-red-200 ring-red-500/35",
    ],
};

const APP_STATUS_BADGE = {
    open: ["Open", "text-emerald-300"],
    closing_soon: ["Closing soon", "text-red-300"],
    upcoming: ["Upcoming", "text-sky-300"],
    closed: ["Closed", "text-zinc-500"],
};

function fmtDate(iso) {
    if (!iso) return "Not specified";
    return new Date(iso).toLocaleDateString("en-IN", {
        day: "numeric",
        month: "short",
        year: "numeric",
    });
}

export default function GovtVacancyList({
    vacancies,
    tracking,
    onSelect,
    onTrack,
}) {
    return (
        <div className="divide-y divide-zinc-800/80 overflow-hidden rounded-xl border border-zinc-800 bg-zinc-900/30">
            {vacancies.map((v) => {
                const track = tracking[v.vacancy_key] || {};
                const [eligLabel, eligCls] =
                    ELIG_BADGE[v.eligibility_status] || ELIG_BADGE.requires_verification;
                const [appLabel, appCls] =
                    APP_STATUS_BADGE[v.application_status] || APP_STATUS_BADGE.open;
                const qualLabel =
                    v.required_degree ||
                    (v.educational_qualifications?.length
                        ? v.educational_qualifications.join(", ")
                        : v.min_qualification || "Not specified");

                return (
                    <div
                        key={v.vacancy_key}
                        onClick={() => onSelect(v)}
                        role="button"
                        tabIndex={0}
                        onKeyDown={(e) => e.key === "Enter" && onSelect(v)}
                        className={`cursor-pointer p-3.5 transition hover:bg-zinc-900/80 sm:px-4 ${
                            track.applied ? "opacity-65" : ""
                        }`}
                    >
                        <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
                            <div className="min-w-0 flex-1">
                                <div className="flex flex-wrap items-center gap-2">
                                    <h3 className="text-sm font-medium text-zinc-100">
                                        {v.title}
                                    </h3>
                                    <span
                                        className={`inline-flex rounded px-2 py-0.5 text-[11px] font-medium ring-1 ring-inset ${eligCls}`}
                                    >
                                        {eligLabel}
                                    </span>
                                    <span className="rounded bg-zinc-800 px-1.5 py-0.5 font-mono text-[11px] text-zinc-300">
                                        Rel {Math.round(v.relevance_score ?? 0)} ({v.relevance_tier})
                                    </span>
                                    {track.applied && (
                                        <span className="rounded bg-emerald-500/20 px-1.5 py-0.5 text-[11px] text-emerald-200">
                                            Applied
                                        </span>
                                    )}
                                </div>

                                <div className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-zinc-400">
                                    <span className="font-medium text-zinc-200">{v.organization}</span>
                                    <span>•</span>
                                    <span>Qual: {qualLabel}</span>
                                    <span>•</span>
                                    <span>Loc: {v.location || "Not specified"}</span>
                                    <span>•</span>
                                    <span>Pay: {v.salary_pay_level || "Not specified"}</span>
                                </div>

                                <div className="mt-1.5 flex flex-wrap items-center gap-x-4 gap-y-1 text-[11px] text-zinc-500">
                                    <span>
                                        Deadline:{" "}
                                        <span className={v.closing_date ? "text-zinc-300" : ""}>
                                            {fmtDate(v.closing_date)}
                                        </span>{" "}
                                        (<span className={appCls}>{appLabel}</span>)
                                    </span>
                                    <span>Discovered: {fmtDate(v.first_discovered_at)}</span>
                                    <span>Source: {v.source_id.toUpperCase()}</span>
                                    {v.vacancies_count != null && (
                                        <span>Vacancies: {v.vacancies_count}</span>
                                    )}
                                </div>
                            </div>

                            <div
                                className="flex shrink-0 items-center gap-1.5"
                                onClick={(e) => e.stopPropagation()}
                            >
                                <button
                                    type="button"
                                    onClick={() => onTrack(v.vacancy_key, { saved: !track.saved })}
                                    className={`rounded-md px-2.5 py-1 text-xs font-medium ring-1 ring-inset ${
                                        track.saved
                                            ? "bg-amber-500/15 text-amber-200 ring-amber-500/35"
                                            : "bg-zinc-900 text-zinc-400 ring-zinc-800 hover:text-zinc-200"
                                    }`}
                                >
                                    {track.saved ? "★ Saved" : "☆ Save"}
                                </button>
                                {(v.pdf_url || v.notification_url) && (
                                    <a
                                        href={v.pdf_url || v.notification_url}
                                        target="_blank"
                                        rel="noopener noreferrer"
                                        className="rounded-md bg-zinc-100 px-2.5 py-1 text-xs font-semibold text-zinc-900 hover:bg-white"
                                    >
                                        {v.pdf_url ? "PDF" : "Notice"} ↗
                                    </a>
                                )}
                            </div>
                        </div>
                    </div>
                );
            })}
        </div>
    );
}
