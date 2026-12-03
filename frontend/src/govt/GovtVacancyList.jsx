/**
 * High-density vacancy list for Government Jobs Intelligence Portal.
 * Displays factual extracted criteria by default, and personalized eligibility
 * badges only when the user enables Personal Eligibility Check in filters.
 */

const ELIGIBILITY_BADGE = {
    eligible_now: ["Eligible now", "bg-emerald-500/15 text-emerald-300 ring-emerald-500/30"],
    potentially_eligible: ["Potentially eligible", "bg-sky-500/15 text-sky-300 ring-sky-500/30"],
    requires_verification: ["Requires verification", "bg-amber-500/15 text-amber-300 ring-amber-500/30"],
    not_eligible: ["Not eligible", "bg-red-500/10 text-red-300 ring-red-500/30"],
};

const APP_STATUS_BADGE = {
    open: ["Open", "text-emerald-300", "bg-emerald-400"],
    closing_soon: ["Closing soon", "text-red-300 font-semibold", "bg-red-400"],
    upcoming: ["Upcoming", "text-sky-300", "bg-sky-400"],
    closed: ["Closed", "text-zinc-500", "bg-zinc-600"],
};

const CATEGORY_LABELS = {
    ap_govt: "AP Govt",
    central_govt: "Central Govt",
    other_state: "State Govt",
    psu: "PSU",
    autonomous: "Autonomous",
};

function fmtDate(iso) {
    if (!iso) return "Not specified";
    return new Date(iso).toLocaleDateString("en-IN", {
        day: "numeric",
        month: "short",
        year: "numeric",
    });
}

function Pill({ children, className = "" }) {
    return (
        <span
            className={`inline-flex items-center rounded-md px-2 py-0.5 text-[11px] font-medium ring-1 ring-inset ${className}`}
        >
            {children}
        </span>
    );
}

export default function GovtVacancyList({
    vacancies,
    tracking = {},
    selectedKey,
    onSelect,
    onToggleSave,
}) {
    return (
        <div className="space-y-2.5">
            {vacancies.map((v) => {
                const visitorStatus = v.visitor_eligibility?.status ?? null;
                const eligBadge = visitorStatus
                    ? ELIGIBILITY_BADGE[visitorStatus] || ELIGIBILITY_BADGE.requires_verification
                    : null;
                const [statusLabel, statusCls, dotCls] =
                    APP_STATUS_BADGE[v.application_status] || APP_STATUS_BADGE.open;
                const track = tracking[v.vacancy_key] || {};
                const isSelected = selectedKey === v.vacancy_key;
                const qualText =
                    v.required_degree ||
                    (v.educational_qualifications?.length
                        ? v.educational_qualifications.join(", ")
                        : v.min_qualification || "Not specified");

                return (
                    <article
                        key={v.vacancy_key}
                        onClick={() => onSelect(v)}
                        className={`group cursor-pointer rounded-2xl border bg-zinc-900/45 p-3.5 transition-all hover:border-zinc-700/90 hover:bg-zinc-900/75 sm:p-4 ${
                            isSelected
                                ? "border-emerald-500/50 bg-zinc-900/90 ring-1 ring-emerald-500/20"
                                : "border-zinc-800/80"
                        } ${track.applied ? "opacity-60" : ""}`}
                    >
                        <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between sm:gap-3">
                            <div className="min-w-0 flex-1">
                                <div className="flex flex-wrap items-baseline gap-x-2 gap-y-1">
                                    <h3 className="text-[15px] font-semibold leading-snug text-zinc-100 transition-colors group-hover:text-emerald-300">
                                        {v.title}
                                    </h3>
                                    {v.notification_number && (
                                        <span className="shrink-0 font-mono text-[11px] text-zinc-500">
                                            #{v.notification_number}
                                        </span>
                                    )}
                                </div>
                                <div className="mt-1 flex flex-wrap items-center gap-x-2 gap-y-0.5 text-xs text-zinc-400">
                                    <span className="font-medium text-zinc-200">{v.organization}</span>
                                    {v.location && (
                                        <>
                                            <span className="text-zinc-700" aria-hidden="true">
                                                •
                                            </span>
                                            <span>{v.location}</span>
                                        </>
                                    )}
                                    {v.vacancies_count != null && (
                                        <>
                                            <span className="text-zinc-700" aria-hidden="true">
                                                •
                                            </span>
                                            <span className="font-mono text-zinc-300">
                                                {v.vacancies_count} posts
                                            </span>
                                        </>
                                    )}
                                </div>
                            </div>

                            {eligBadge && (
                                <Pill className={`self-start ${eligBadge[1]}`}>{eligBadge[0]}</Pill>
                            )}
                        </div>

                        <div className="mt-2.5 flex flex-wrap items-center gap-1.5">
                            <Pill className="bg-zinc-800/80 text-zinc-300 ring-zinc-700">
                                {CATEGORY_LABELS[v.govt_category] || v.govt_category}
                            </Pill>
                            <Pill className="bg-zinc-900 text-zinc-300 ring-zinc-700/80">
                                Qual: {qualText}
                            </Pill>
                            {v.salary_pay_level && (
                                <Pill className="bg-emerald-500/10 text-emerald-200 ring-emerald-500/25">
                                    {v.salary_pay_level}
                                </Pill>
                            )}
                            {v.final_year_eligible === true && (
                                <Pill className="bg-sky-500/15 text-sky-300 ring-sky-500/30">
                                    Final year allowed
                                </Pill>
                            )}
                            {v.experience_min_years === 0 && (
                                <Pill className="bg-emerald-500/15 text-emerald-300 ring-emerald-500/30">
                                    Freshers OK
                                </Pill>
                            )}
                            {v.experience_min_years > 0 && (
                                <Pill className="bg-amber-500/10 text-amber-300 ring-amber-500/30">
                                    {v.experience_min_years}+ yrs exp
                                </Pill>
                            )}
                        </div>

                        <div className="mt-3.5 flex flex-wrap items-center justify-between gap-2.5 border-t border-zinc-800/60 pt-3">
                            <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-[11px] text-zinc-500">
                                <span className={`inline-flex items-center gap-1.5 ${statusCls}`}>
                                    <span className={`h-1.5 w-1.5 rounded-full ${dotCls}`} />
                                    {statusLabel}
                                    {v.closing_date ? ` · Due ${fmtDate(v.closing_date)}` : ""}
                                </span>
                                <span>Found {fmtDate(v.first_discovered_at)}</span>
                                <span className="font-mono uppercase text-zinc-400">{v.source_id}</span>
                                {track.applied && (
                                    <span className="font-medium text-emerald-400">✓ Applied</span>
                                )}
                            </div>

                            <div className="flex shrink-0 items-center gap-1.5">
                                <button
                                    type="button"
                                    onClick={(e) => {
                                        e.stopPropagation();
                                        onToggleSave(v);
                                    }}
                                    className={`rounded-lg px-2.5 py-1.5 text-xs font-medium ring-1 ring-inset transition sm:py-1 ${
                                        track.saved
                                            ? "bg-amber-500/15 text-amber-200 ring-amber-500/30"
                                            : "bg-zinc-900 text-zinc-400 ring-zinc-800 hover:bg-zinc-800 hover:text-zinc-200"
                                    }`}
                                >
                                    {track.saved ? "★ Saved" : "☆ Save"}
                                </button>
                                {v.pdf_url && (
                                    <a
                                        href={v.pdf_url}
                                        target="_blank"
                                        rel="noopener noreferrer"
                                        onClick={(e) => e.stopPropagation()}
                                        className="rounded-lg bg-zinc-900 px-2.5 py-1.5 text-xs font-medium text-zinc-300 ring-1 ring-inset ring-zinc-800 transition hover:bg-zinc-800 hover:text-white sm:py-1"
                                    >
                                        PDF
                                    </a>
                                )}
                                {(v.application_url || v.notification_url) && (
                                    <a
                                        href={v.application_url || v.notification_url}
                                        target="_blank"
                                        rel="noopener noreferrer"
                                        onClick={(e) => e.stopPropagation()}
                                        className="rounded-lg bg-emerald-500/15 px-3 py-1.5 text-xs font-semibold text-emerald-300 ring-1 ring-inset ring-emerald-500/30 transition hover:bg-emerald-500/25 sm:py-1"
                                    >
                                        Official →
                                    </a>
                                )}
                            </div>
                        </div>
                    </article>
                );
            })}
        </div>
    );
}
