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
    open: ["Open", "text-emerald-300"],
    closing_soon: ["Closing soon", "text-red-300 font-semibold"],
    upcoming: ["Upcoming", "text-sky-300"],
    closed: ["Closed", "text-zinc-500"],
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

export default function GovtVacancyList({
    vacancies,
    tracking = {},
    selectedKey,
    onSelect,
    onToggleSave,
}) {
    return (
        <div className="overflow-hidden rounded-lg border border-zinc-800 bg-zinc-900/30">
            <div className="divide-y divide-zinc-800/80">
                {vacancies.map((v) => {
                    const visitorStatus = v.visitor_eligibility?.status ?? null;
                    const eligBadge = visitorStatus
                        ? ELIGIBILITY_BADGE[visitorStatus] || ELIGIBILITY_BADGE.requires_verification
                        : null;
                    const [statusLabel, statusCls] =
                        APP_STATUS_BADGE[v.application_status] || APP_STATUS_BADGE.open;
                    const track = tracking[v.vacancy_key] || {};
                    const isSelected = selectedKey === v.vacancy_key;
                    const qualText =
                        v.required_degree ||
                        (v.educational_qualifications?.length
                            ? v.educational_qualifications.join(", ")
                            : v.min_qualification || "Not specified");

                    return (
                        <div
                            key={v.vacancy_key}
                            onClick={() => onSelect(v)}
                            className={`cursor-pointer px-3.5 py-3 transition hover:bg-zinc-900/80 ${
                                isSelected ? "bg-zinc-900 ring-1 ring-inset ring-zinc-700" : ""
                            } ${track.applied ? "opacity-65" : ""}`}
                        >
                            <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
                                <div className="min-w-0 flex-1">
                                    <div className="flex flex-wrap items-center gap-2">
                                        <span className="font-medium text-zinc-100 hover:underline">
                                            {v.title}
                                        </span>
                                        {v.notification_number && (
                                            <span className="font-mono text-[11px] text-zinc-500">
                                                #{v.notification_number}
                                            </span>
                                        )}
                                    </div>
                                    <div className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-zinc-400">
                                        <span className="font-medium text-zinc-300">{v.organization}</span>
                                        <span>Qual: {qualText}</span>
                                        <span>Loc: {v.location || "Not specified"}</span>
                                        <span>Pay: {v.salary_pay_level || "Not specified"}</span>
                                        {v.vacancies_count != null && (
                                            <span>Posts: {v.vacancies_count}</span>
                                        )}
                                    </div>
                                </div>

                                <div className="flex shrink-0 flex-wrap items-center gap-1.5 sm:justify-end">
                                    {eligBadge ? (
                                        <span
                                            className={`rounded-md px-2 py-0.5 text-[11px] font-medium ring-1 ring-inset ${eligBadge[1]}`}
                                        >
                                            {eligBadge[0]}
                                        </span>
                                    ) : (
                                        <>
                                            <span className="rounded-md bg-zinc-800/80 px-2 py-0.5 text-[11px] text-zinc-300 ring-1 ring-inset ring-zinc-700">
                                                {CATEGORY_LABELS[v.govt_category] || v.govt_category}
                                            </span>
                                            {v.final_year_eligible === true && (
                                                <span className="rounded-md bg-sky-500/15 px-2 py-0.5 text-[11px] text-sky-300 ring-1 ring-inset ring-sky-500/30">
                                                    Final year allowed
                                                </span>
                                            )}
                                            {v.experience_min_years === 0 && (
                                                <span className="rounded-md bg-emerald-500/15 px-2 py-0.5 text-[11px] text-emerald-300 ring-1 ring-inset ring-emerald-500/30">
                                                    Freshers OK
                                                </span>
                                            )}
                                            {v.experience_min_years > 0 && (
                                                <span className="rounded-md bg-amber-500/10 px-2 py-0.5 text-[11px] text-amber-300 ring-1 ring-inset ring-amber-500/30">
                                                    {v.experience_min_years}+ yrs exp
                                                </span>
                                            )}
                                        </>
                                    )}

                                    <button
                                        type="button"
                                        onClick={(e) => {
                                            e.stopPropagation();
                                            onToggleSave(v);
                                        }}
                                        className={`rounded-md px-2 py-0.5 text-xs ring-1 ring-inset ${
                                            track.saved
                                                ? "bg-amber-500/15 text-amber-200 ring-amber-500/30"
                                                : "bg-zinc-900 text-zinc-400 ring-zinc-800 hover:text-zinc-200"
                                        }`}
                                    >
                                        {track.saved ? "Saved" : "Save"}
                                    </button>
                                </div>
                            </div>

                            <div className="mt-2 flex flex-wrap items-center justify-between gap-2 text-[11px] text-zinc-500">
                                <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
                                    <span className={statusCls}>
                                        {statusLabel}
                                        {v.closing_date ? ` · Due ${fmtDate(v.closing_date)}` : ""}
                                    </span>
                                    <span>Discovered: {fmtDate(v.first_discovered_at)}</span>
                                    <span className="uppercase">Source: {v.source_id}</span>
                                    {track.applied && (
                                        <span className="text-emerald-400">Applied</span>
                                    )}
                                </div>
                                <div className="flex items-center gap-2">
                                    {v.pdf_url && (
                                        <a
                                            href={v.pdf_url}
                                            target="_blank"
                                            rel="noopener noreferrer"
                                            onClick={(e) => e.stopPropagation()}
                                            className="text-zinc-300 underline hover:text-white"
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
                                            className="text-emerald-400 underline hover:text-emerald-300"
                                        >
                                            Official Link →
                                        </a>
                                    )}
                                </div>
                            </div>
                        </div>
                    );
                })}
            </div>
        </div>
    );
}
