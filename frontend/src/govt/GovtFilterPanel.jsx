/**
 * High-density advanced filtering sidebar for Government Jobs Portal.
 * Includes opt-in personalized Eligibility Checker so public visitors only see
 * eligibility verdicts for their own chosen profile.
 */
import { USER_QUAL_PRESETS } from "./eligibility.js";
import {
    APP_STATUS_OPTIONS,
    CATEGORY_OPTIONS,
    EDUCATION_OPTIONS,
    ELIGIBILITY_OPTIONS,
    SECTOR_OPTIONS,
} from "./filters.js";

function Section({ title, children }) {
    return (
        <div className="border-b border-zinc-800/80 px-4 py-3">
            <h3 className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-zinc-500">
                {title}
            </h3>
            {children}
        </div>
    );
}

function ChipGroup({ options, selected, onToggle }) {
    return (
        <div className="flex flex-wrap gap-1.5">
            {options.map(([value, label]) => {
                const active = selected.includes(value);
                return (
                    <button
                        key={value}
                        type="button"
                        aria-pressed={active}
                        onClick={() => onToggle(value)}
                        className={`rounded-lg px-2.5 py-1.5 text-xs font-medium ring-1 ring-inset transition md:px-2 md:py-1 ${
                            active
                                ? "bg-emerald-500/15 text-emerald-200 ring-emerald-500/40"
                                : "bg-zinc-900 text-zinc-400 ring-zinc-800 hover:bg-zinc-800 hover:text-zinc-200"
                        }`}
                    >
                        {label}
                    </button>
                );
            })}
        </div>
    );
}

export default function GovtFilterPanel({
    filters,
    patch,
    visitorElig,
    onUpdateVisitorElig,
    onReset,
    onClose = null,
    activeCount = 0,
    savedCount = 0,
}) {
    const toggleIn = (key, value) => {
        const cur = filters[key] ?? [];
        patch({
            [key]: cur.includes(value) ? cur.filter((v) => v !== value) : [...cur, value],
        });
    };

    const toggleEligFilter = (value) => {
        if (!visitorElig.enabled) {
            onUpdateVisitorElig({ enabled: true });
        }
        toggleIn("eligibility", value);
    };

    const inputCls =
        "w-full rounded-lg border border-zinc-800 bg-zinc-900 px-3 py-2 text-base text-zinc-100 placeholder-zinc-600 outline-none focus:border-emerald-500/50 md:px-2.5 md:py-1.5 md:text-xs";

    return (
        <aside
            className={`flex flex-col bg-zinc-900/20 ${
                onClose ? "" : "h-full overflow-y-auto border-r border-zinc-800/80"
            }`}
        >
            <div
                className={`flex items-center justify-between border-b border-zinc-800/80 px-4 py-3 ${
                    onClose ? "sticky top-0 z-10 bg-zinc-950/95 backdrop-blur" : ""
                }`}
            >
                <span className="text-sm font-semibold text-zinc-100">
                    Govt Filters
                    {activeCount > 0 && (
                        <span className="ml-1.5 rounded bg-emerald-500/15 px-1.5 py-0.5 text-[10px] font-medium text-emerald-300">
                            {activeCount}
                        </span>
                    )}
                </span>
                <div className="flex items-center gap-1.5">
                    <button
                        type="button"
                        onClick={onReset}
                        className="rounded-md px-2 py-1.5 text-xs text-zinc-400 hover:text-zinc-200 md:px-0 md:py-0 md:text-[11px]"
                    >
                        Reset
                    </button>
                    {onClose && (
                        <button
                            type="button"
                            onClick={onClose}
                            aria-label="Close filters"
                            className="rounded-md p-2 text-zinc-400 hover:bg-zinc-800 hover:text-zinc-200"
                        >
                            <svg viewBox="0 0 20 20" fill="currentColor" aria-hidden="true" className="h-4 w-4">
                                <path d="M4.3 4.3a1 1 0 0 1 1.4 0L10 8.6l4.3-4.3a1 1 0 1 1 1.4 1.4L11.4 10l4.3 4.3a1 1 0 0 1-1.4 1.4L10 11.4l-4.3 4.3a1 1 0 0 1-1.4-1.4L8.6 10 4.3 5.7a1 1 0 0 1 0-1.4Z" />
                            </svg>
                        </button>
                    )}
                </div>
            </div>

            {!onClose && (
                <Section title="Search">
                    <input
                        type="search"
                        value={filters.q}
                        onChange={(e) => patch({ q: e.target.value })}
                        placeholder="Title, org, advt no., branch..."
                        className={inputCls}
                    />
                </Section>
            )}

            <Section title="My Eligibility Check (Optional)">
                <label className="flex cursor-pointer items-start gap-2.5 py-1 text-xs text-zinc-200">
                    <input
                        type="checkbox"
                        checked={visitorElig.enabled}
                        onChange={(e) => {
                            const on = e.target.checked;
                            onUpdateVisitorElig({ enabled: on });
                            if (!on && filters.eligibility.length) {
                                patch({ eligibility: [] });
                            }
                        }}
                        className="mt-0.5 h-4 w-4 shrink-0 accent-emerald-500 md:h-3.5 md:w-3.5"
                    />
                    <span>
                        <span className="font-medium text-zinc-100">Check my eligibility</span>
                        <span className="mt-0.5 block text-[11px] text-zinc-500">
                            Evaluates notices against your chosen education, branch &amp; age.
                        </span>
                    </span>
                </label>

                {visitorElig.enabled && (
                    <div className="mt-2.5 space-y-2 rounded-xl border border-emerald-500/25 bg-emerald-500/[0.04] p-2.5">
                        <select
                            value={visitorElig.qualification_mode}
                            onChange={(e) =>
                                onUpdateVisitorElig({ qualification_mode: e.target.value })
                            }
                            className={inputCls}
                        >
                            {USER_QUAL_PRESETS.map(([val, lbl]) => (
                                <option key={val} value={val}>
                                    {lbl}
                                </option>
                            ))}
                        </select>

                        {visitorElig.qualification_mode === "final_year_btech" && (
                            <input
                                type="number"
                                value={visitorElig.graduation_year}
                                onChange={(e) =>
                                    onUpdateVisitorElig({ graduation_year: Number(e.target.value) || 2027 })
                                }
                                placeholder="Graduation year (e.g. 2027)"
                                className={inputCls}
                            />
                        )}

                        <input
                            type="text"
                            value={visitorElig.branch}
                            onChange={(e) => onUpdateVisitorElig({ branch: e.target.value })}
                            placeholder="Branch (e.g. Computer Science, Any)"
                            className={inputCls}
                        />

                        <div className="grid grid-cols-2 gap-1.5">
                            <input
                                type="number"
                                min="14"
                                max="65"
                                value={visitorElig.age}
                                onChange={(e) => onUpdateVisitorElig({ age: e.target.value })}
                                placeholder="Age (yrs)"
                                className={inputCls}
                            />
                            <input
                                type="number"
                                step="0.5"
                                min="0"
                                value={visitorElig.experience_years}
                                onChange={(e) =>
                                    onUpdateVisitorElig({ experience_years: e.target.value })
                                }
                                placeholder="Exp (yrs)"
                                className={inputCls}
                            />
                        </div>

                        <input
                            type="text"
                            value={visitorElig.domicile_state}
                            onChange={(e) => onUpdateVisitorElig({ domicile_state: e.target.value })}
                            placeholder="Home State (e.g. Andhra Pradesh)"
                            className={inputCls}
                        />
                    </div>
                )}

                <div className="mt-2.5">
                    <ChipGroup
                        options={ELIGIBILITY_OPTIONS}
                        selected={filters.eligibility}
                        onToggle={toggleEligFilter}
                    />
                </div>
            </Section>

            <Section title="Government Category">
                <ChipGroup
                    options={CATEGORY_OPTIONS}
                    selected={filters.category}
                    onToggle={(v) => toggleIn("category", v)}
                />
            </Section>

            <Section title="Application Status">
                <ChipGroup
                    options={APP_STATUS_OPTIONS}
                    selected={filters.application_status}
                    onToggle={(v) => toggleIn("application_status", v)}
                />
                <div className="mt-2 flex flex-wrap gap-1.5">
                    {[
                        [null, "All Roles"],
                        [true, "Technical"],
                        [false, "Non-Tech"],
                    ].map(([val, lbl]) => (
                        <button
                            key={lbl}
                            type="button"
                            onClick={() => patch({ technical_only: val })}
                            className={`rounded-lg px-2.5 py-1.5 text-xs font-medium ring-1 ring-inset transition md:px-2 md:py-1 ${
                                filters.technical_only === val
                                    ? "bg-zinc-100 text-zinc-900 ring-zinc-100"
                                    : "bg-zinc-900 text-zinc-400 ring-zinc-800 hover:text-zinc-200"
                            }`}
                        >
                            {lbl}
                        </button>
                    ))}
                </div>
            </Section>

            <Section title="Education Required">
                <ChipGroup
                    options={EDUCATION_OPTIONS}
                    selected={filters.education}
                    onToggle={(v) => toggleIn("education", v)}
                />
            </Section>

            <Section title="Sector">
                <ChipGroup
                    options={SECTOR_OPTIONS}
                    selected={filters.sector}
                    onToggle={(v) => toggleIn("sector", v)}
                />
            </Section>

            <Section title="Additional Criteria">
                <div className="space-y-2">
                    <input
                        type="text"
                        value={filters.location}
                        onChange={(e) => patch({ location: e.target.value })}
                        placeholder="Location (e.g. Andhra Pradesh, Hyderabad)"
                        className={inputCls}
                    />
                    <input
                        type="text"
                        value={filters.organization}
                        onChange={(e) => patch({ organization: e.target.value })}
                        placeholder="Organization (e.g. ISRO, APPSC, SBI)"
                        className={inputCls}
                    />
                    <input
                        type="text"
                        value={filters.branch}
                        onChange={(e) => patch({ branch: e.target.value })}
                        placeholder="Required Branch (e.g. CSE, IT)"
                        className={inputCls}
                    />
                    <div className="grid grid-cols-2 gap-2">
                        <input
                            type="number"
                            value={filters.salary_min}
                            onChange={(e) => patch({ salary_min: e.target.value })}
                            placeholder="Min salary (₹)"
                            className={inputCls}
                        />
                        <input
                            type="number"
                            value={filters.max_age_limit}
                            onChange={(e) => patch({ max_age_limit: e.target.value })}
                            placeholder="Age limit >="
                            className={inputCls}
                        />
                    </div>
                    <div className="grid grid-cols-2 gap-2">
                        <input
                            type="number"
                            step="0.5"
                            value={filters.max_experience_years}
                            onChange={(e) => patch({ max_experience_years: e.target.value })}
                            placeholder="Max exp (yrs)"
                            className={inputCls}
                        />
                        <select
                            value={filters.closing_within_days ?? ""}
                            onChange={(e) =>
                                patch({
                                    closing_within_days: e.target.value ? Number(e.target.value) : null,
                                })
                            }
                            className={inputCls}
                        >
                            <option value="">Any deadline</option>
                            <option value="3">Closing in 3d</option>
                            <option value="7">Closing in 7d</option>
                            <option value="15">Closing in 15d</option>
                            <option value="30">Closing in 30d</option>
                        </select>
                    </div>
                </div>
            </Section>

            <Section title="Personal Tracking">
                <label className="flex cursor-pointer items-center gap-2.5 py-1.5 text-sm text-zinc-300 md:py-1 md:text-xs">
                    <input
                        type="checkbox"
                        checked={filters.saved_only}
                        onChange={(e) => patch({ saved_only: e.target.checked })}
                        className="h-4 w-4 accent-emerald-500 md:h-3.5 md:w-3.5"
                    />
                    Saved only ({savedCount})
                </label>
                <label className="flex cursor-pointer items-center gap-2.5 py-1.5 text-sm text-zinc-300 md:py-1 md:text-xs">
                    <input
                        type="checkbox"
                        checked={filters.hide_not_interested}
                        onChange={(e) => patch({ hide_not_interested: e.target.checked })}
                        className="h-4 w-4 accent-emerald-500 md:h-3.5 md:w-3.5"
                    />
                    Hide not interested
                </label>
            </Section>
        </aside>
    );
}
