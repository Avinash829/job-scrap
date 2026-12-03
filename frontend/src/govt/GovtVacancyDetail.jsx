/**
 * Vacancy Detail Drawer / Modal for Government Jobs Portal.
 * Displays all extracted notification fields ("Not specified" for nulls),
 * neutral notification summary (and optional visitor-configured eligibility breakdown),
 * official links, and user tracking actions.
 */
import { useEffect, useState } from "react";

function fmtDate(iso) {
    if (!iso) return "Not specified";
    return new Date(iso).toLocaleDateString("en-IN", {
        day: "numeric",
        month: "short",
        year: "numeric",
    });
}

function SpecRow({ label, value }) {
    return (
        <div className="border-b border-zinc-800/60 py-2 sm:grid sm:grid-cols-[170px_1fr] sm:gap-3">
            <dt className="text-xs font-medium text-zinc-500">{label}</dt>
            <dd className="mt-0.5 text-xs text-zinc-200 sm:mt-0">
                {value !== null && value !== undefined && value !== "" ? value : "Not specified"}
            </dd>
        </div>
    );
}

const ACTION_BTNS = [
    ["saved", "Save Job", "Saved"],
    ["interested", "Interested", "Interested ✓"],
    ["not_interested", "Not Interested", "Hidden"],
    ["applied", "Mark Applied", "Applied ✓"],
    ["not_eligible", "Mark Not Eligible", "Not Eligible"],
];

export default function GovtVacancyDetail({
    vacancy,
    tracking = {},
    visitorEligEnabled = false,
    onEnableVisitorElig,
    onClose,
    onUpdateTracking,
}) {
    const [notes, setNotes] = useState(tracking.notes || "");
    const [savedNotesMsg, setSavedNotesMsg] = useState("");
    const ve = vacancy.visitor_eligibility || {};

    useEffect(() => {
        setNotes(tracking.notes || "");
    }, [vacancy.vacancy_key, tracking.notes]);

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

    const saveNotes = async () => {
        if (onUpdateTracking) {
            await onUpdateTracking(vacancy.vacancy_key, { notes });
            setSavedNotesMsg("Saved");
            setTimeout(() => setSavedNotesMsg(""), 1500);
        }
    };

    return (
        <div className="fixed inset-0 z-50 flex justify-end" role="dialog" aria-modal="true">
            <button
                type="button"
                onClick={onClose}
                className="fixed inset-0 bg-black/75 backdrop-blur-[1px]"
                aria-label="Close vacancy details"
            />
            <div className="relative z-10 flex h-[100dvh] w-full max-w-2xl flex-col border-l border-zinc-800 bg-zinc-950 shadow-2xl">
                <header className="flex shrink-0 items-start justify-between gap-3 border-b border-zinc-800 bg-zinc-950/95 px-4 py-3.5 backdrop-blur sm:px-5 sm:py-4">
                    <div className="min-w-0">
                        <h2 className="text-base font-semibold leading-snug text-zinc-100">
                            {vacancy.title}
                        </h2>
                        <p className="mt-0.5 text-xs text-zinc-400">
                            {vacancy.organization}
                            {vacancy.department ? ` · ${vacancy.department}` : ""}
                        </p>
                    </div>
                    <button
                        type="button"
                        onClick={onClose}
                        className="shrink-0 rounded-lg px-3 py-1.5 text-xs font-medium text-zinc-300 ring-1 ring-inset ring-zinc-800 hover:bg-zinc-800"
                    >
                        Close
                    </button>
                </header>

                <div className="min-h-0 flex-1 space-y-5 overflow-y-auto px-4 py-4 pb-[max(1.25rem,env(safe-area-inset-bottom))] sm:px-5">
                    {/* Verification Links */}
                    <div className="flex flex-wrap gap-2">
                        {vacancy.application_url && (
                            <a
                                href={vacancy.application_url}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="rounded-lg bg-emerald-500 px-3.5 py-2 text-xs font-semibold text-zinc-950 hover:bg-emerald-400"
                            >
                                Official Apply / Portal →
                            </a>
                        )}
                        {vacancy.notification_url && (
                            <a
                                href={vacancy.notification_url}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="rounded-lg bg-zinc-900 px-3 py-2 text-xs font-medium text-zinc-200 ring-1 ring-zinc-800 hover:bg-zinc-800"
                            >
                                Official Notification
                            </a>
                        )}
                        {vacancy.pdf_url && (
                            <a
                                href={vacancy.pdf_url}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="rounded-lg bg-zinc-900 px-3 py-2 text-xs font-medium text-zinc-200 ring-1 ring-zinc-800 hover:bg-zinc-800"
                            >
                                Notification PDF
                            </a>
                        )}
                        {vacancy.source_website && (
                            <a
                                href={vacancy.source_website}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="rounded-lg bg-zinc-900 px-3 py-2 text-xs font-medium text-zinc-400 ring-1 ring-zinc-800 hover:text-zinc-200"
                            >
                                Source Website
                            </a>
                        )}
                    </div>

                    {/* Neutral Notification Criteria & Optional Visitor Eligibility */}
                    <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                        <div className="rounded-lg border border-zinc-800 bg-zinc-900/40 p-3.5">
                            <p className="text-[11px] font-semibold uppercase tracking-wider text-zinc-500">
                                Extracted Criteria
                            </p>
                            <dl className="mt-2 space-y-1.5 text-xs">
                                <div className="flex justify-between gap-2">
                                    <dt className="text-zinc-500">Qualification:</dt>
                                    <dd className="text-right text-zinc-200">
                                        {vacancy.min_qualification ||
                                            vacancy.required_degree ||
                                            (vacancy.educational_qualifications?.length
                                                ? vacancy.educational_qualifications.join(", ")
                                                : "Not specified")}
                                    </dd>
                                </div>
                                <div className="flex justify-between gap-2">
                                    <dt className="text-zinc-500">Experience:</dt>
                                    <dd className="text-right text-zinc-200">
                                        {vacancy.experience_required ||
                                            (vacancy.experience_min_years > 0
                                                ? `${vacancy.experience_min_years}+ yrs`
                                                : vacancy.experience_min_years === 0
                                                ? "Freshers eligible (0 yrs)"
                                                : "Not specified")}
                                    </dd>
                                </div>
                                <div className="flex justify-between gap-2">
                                    <dt className="text-zinc-500">Final Year Students:</dt>
                                    <dd className="text-right text-zinc-200">
                                        {vacancy.final_year_eligible === true
                                            ? "Allowed (verify cutoff date)"
                                            : vacancy.final_year_eligible === false
                                            ? "Completed degree required"
                                            : "Verify in notification"}
                                    </dd>
                                </div>
                                <div className="flex justify-between gap-2">
                                    <dt className="text-zinc-500">Age Limits:</dt>
                                    <dd className="text-right text-zinc-200">
                                        {vacancy.min_age || vacancy.max_age
                                            ? `${vacancy.min_age ?? "?"} – ${vacancy.max_age ?? "?"} yrs`
                                            : "Not specified"}
                                    </dd>
                                </div>
                            </dl>
                        </div>

                        <div className="rounded-lg border border-zinc-800 bg-zinc-900/40 p-3.5">
                            <p className="text-[11px] font-semibold uppercase tracking-wider text-zinc-500">
                                Personal Eligibility Check
                            </p>
                            {visitorEligEnabled && ve.status ? (
                                <>
                                    <p className="mt-1 text-sm font-semibold text-zinc-100">
                                        {ve.status.replace(/_/g, " ").toUpperCase()}
                                    </p>
                                    {ve.reasons?.length > 0 && (
                                        <ul className="mt-2 list-disc space-y-1 pl-4 text-xs text-zinc-300">
                                            {ve.reasons.map((r, i) => (
                                                <li key={i}>{r}</li>
                                            ))}
                                        </ul>
                                    )}
                                    {ve.missing_info?.length > 0 && (
                                        <div className="mt-2.5 rounded border border-amber-500/20 bg-amber-500/10 p-2 text-[11px] text-amber-200">
                                            <p className="font-semibold">Verify before applying:</p>
                                            <ul className="mt-0.5 list-disc pl-4">
                                                {ve.missing_info.map((m, i) => (
                                                    <li key={i}>{m}</li>
                                                ))}
                                            </ul>
                                        </div>
                                    )}
                                </>
                            ) : (
                                <div className="mt-1.5 space-y-2">
                                    <p className="text-xs leading-relaxed text-zinc-400">
                                        Eligibility is not pre-labeled because visitors have different degrees, branches, experience, and ages.
                                    </p>
                                    {onEnableVisitorElig && (
                                        <button
                                            type="button"
                                            onClick={onEnableVisitorElig}
                                            className="rounded-lg bg-indigo-500/20 px-3 py-1.5 text-xs font-medium text-indigo-200 ring-1 ring-inset ring-indigo-500/40 hover:bg-indigo-500/30"
                                        >
                                            Enable My Eligibility Check
                                        </button>
                                    )}
                                </div>
                            )}
                        </div>
                    </div>

                    {/* Tracking Actions */}
                    <div className="rounded-lg border border-zinc-800 bg-zinc-900/30 p-3.5">
                        <p className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-zinc-500">
                            Actions &amp; Notes
                        </p>
                        <div className="flex flex-wrap gap-1.5">
                            {ACTION_BTNS.map(([key, idle, active]) => {
                                const on = !!tracking[key];
                                return (
                                    <button
                                        key={key}
                                        type="button"
                                        onClick={() =>
                                            onUpdateTracking && onUpdateTracking(vacancy.vacancy_key, { [key]: !on })
                                        }
                                        className={`rounded-md px-2.5 py-1.5 text-xs font-medium ring-1 ring-inset ${
                                            on
                                                ? "bg-emerald-500/20 text-emerald-200 ring-emerald-500/40"
                                                : "bg-zinc-900 text-zinc-400 ring-zinc-800 hover:text-zinc-200"
                                        }`}
                                    >
                                        {on ? active : idle}
                                    </button>
                                );
                            })}
                        </div>
                        <div className="mt-3 flex flex-col gap-2 sm:flex-row">
                            <input
                                type="text"
                                value={notes}
                                onChange={(e) => setNotes(e.target.value)}
                                placeholder="Add personal notes (e.g. exam center, fee, syllabus reminder)..."
                                className="flex-1 rounded-lg border border-zinc-800 bg-zinc-900 px-3 py-2 text-base text-zinc-100 placeholder-zinc-600 outline-none focus:border-emerald-500/50 sm:py-1.5 sm:text-xs"
                            />
                            <button
                                type="button"
                                onClick={saveNotes}
                                className="shrink-0 rounded-lg bg-zinc-800 px-3.5 py-2 text-xs font-medium text-zinc-100 hover:bg-zinc-700 sm:py-1.5"
                            >
                                {savedNotesMsg || "Save Note"}
                            </button>
                        </div>
                    </div>

                    {/* Extracted Notification Details */}
                    <div>
                        <h3 className="mb-1 text-[11px] font-semibold uppercase tracking-wider text-zinc-500">
                            Extracted Vacancy Specifications
                        </h3>
                        <dl>
                            <SpecRow label="Notification Number" value={vacancy.notification_number} />
                            <SpecRow label="Category / Sector" value={`${vacancy.govt_category} · ${vacancy.sector}`} />
                            <SpecRow
                                label="Role Type"
                                value={
                                    vacancy.is_technical === true
                                        ? "Technical"
                                        : vacancy.is_technical === false
                                        ? "Non-Technical"
                                        : "Not specified"
                                }
                            />
                            <SpecRow label="Location" value={vacancy.location} />
                            <SpecRow label="Vacancies Count" value={vacancy.vacancies_count} />
                            <SpecRow label="Minimum Qualification" value={vacancy.min_qualification} />
                            <SpecRow label="Required Degree" value={vacancy.required_degree} />
                            <SpecRow label="Specialization / Branch" value={vacancy.required_specialization} />
                            <SpecRow
                                label="Qualifications Listed"
                                value={
                                    vacancy.educational_qualifications?.length
                                        ? vacancy.educational_qualifications.join(", ")
                                        : "Not specified"
                                }
                            />
                            <SpecRow
                                label="Age Limits"
                                value={
                                    vacancy.min_age || vacancy.max_age
                                        ? `${vacancy.min_age ?? "?"} – ${vacancy.max_age ?? "?"} years`
                                        : "Not specified"
                                }
                            />
                            <SpecRow label="Age Relaxation" value={vacancy.age_relaxation} />
                            <SpecRow label="Experience Required" value={vacancy.experience_required} />
                            <SpecRow label="Salary / Pay Level" value={vacancy.salary_pay_level} />
                            <SpecRow label="Application Fee" value={vacancy.application_fee} />
                            <SpecRow label="Selection Process" value={vacancy.selection_process} />
                            <SpecRow label="Examination Details" value={vacancy.exam_details} />
                            <SpecRow label="Opening Date" value={fmtDate(vacancy.opening_date)} />
                            <SpecRow label="Closing Date" value={fmtDate(vacancy.closing_date)} />
                            <SpecRow label="Qual. Cutoff Date" value={fmtDate(vacancy.qualification_cutoff_date)} />
                            <SpecRow label="Posted Date" value={fmtDate(vacancy.posted_date)} />
                            <SpecRow label="Last Updated" value={fmtDate(vacancy.last_updated_date)} />
                            <SpecRow label="Discovered Date" value={fmtDate(vacancy.last_discovered_date)} />
                            <SpecRow label="Summary / Description" value={vacancy.description} />
                        </dl>
                    </div>
                </div>
            </div>
        </div>
    );
}
