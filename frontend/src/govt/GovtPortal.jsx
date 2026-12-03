/**
 * Government Jobs Intelligence Portal - India (Second Primary Panel).
 * Works cleanly for any public visitor with opt-in personal eligibility filtering.
 */
import { useEffect, useMemo, useState } from "react";
import GovtFilterPanel from "./GovtFilterPanel.jsx";
import GovtProfileModal from "./GovtProfileModal.jsx";
import GovtSourcesModal from "./GovtSourcesModal.jsx";
import GovtVacancyDetail from "./GovtVacancyDetail.jsx";
import GovtVacancyList from "./GovtVacancyList.jsx";
import {
    loadGovtPortalData,
    triggerGovtScrape,
    updateGovtProfile,
    updateGovtTracking,
} from "./api.js";
import {
    DEFAULT_USER_ELIGIBILITY,
    evaluateVacancyForVisitor,
} from "./eligibility.js";
import {
    DEFAULT_GOVT_FILTERS,
    GOVT_PAGE_SIZE,
    GOVT_SORTS,
    applyGovtFilters,
    computeGovtOverview,
    countGovtActiveFilters,
    sortGovtVacancies,
} from "./filters.js";

const VISITOR_ELIG_KEY = "jobscrap.govt.visitorEligibility";

function loadVisitorElig() {
    try {
        const raw = localStorage.getItem(VISITOR_ELIG_KEY);
        return raw ? { ...DEFAULT_USER_ELIGIBILITY, ...JSON.parse(raw) } : DEFAULT_USER_ELIGIBILITY;
    } catch {
        return DEFAULT_USER_ELIGIBILITY;
    }
}

function Metric({ label, value, tone = "text-zinc-100", onClick }) {
    return (
        <button
            type="button"
            onClick={onClick}
            className="flex flex-col rounded-lg border border-zinc-800/80 bg-zinc-900/40 px-3 py-2 text-left transition hover:border-zinc-700 hover:bg-zinc-900/80"
        >
            <span className="text-[11px] text-zinc-500">{label}</span>
            <span className={`mt-0.5 font-mono text-base font-semibold ${tone}`}>{value}</span>
        </button>
    );
}

export default function GovtPortal() {
    const [filters, setFilters] = useState(DEFAULT_GOVT_FILTERS);
    const [visitorElig, setVisitorElig] = useState(loadVisitorElig);
    const [page, setPage] = useState(1);
    const [data, setData] = useState({
        vacancies: [],
        sources: [],
        schedule: { daily_time_ist: "07:00" },
        profile: null,
        tracking: {},
        origin: "loading",
        generatedAt: null,
    });
    const [loading, setLoading] = useState(true);
    const [selectedVacancy, setSelectedVacancy] = useState(null);
    const [profileOpen, setProfileOpen] = useState(false);
    const [sourcesOpen, setSourcesOpen] = useState(false);
    const [mobileFiltersOpen, setMobileFiltersOpen] = useState(false);

    const refresh = () => {
        const ctrl = new AbortController();
        setLoading(true);
        loadGovtPortalData(ctrl.signal)
            .then((res) => setData(res))
            .finally(() => setLoading(false));
        return () => ctrl.abort();
    };

    useEffect(() => refresh(), []);

    const updateVisitorElig = (changes) => {
        setVisitorElig((prev) => {
            const next = { ...prev, ...changes };
            try {
                localStorage.setItem(VISITOR_ELIG_KEY, JSON.stringify(next));
            } catch {
                /* ignore */
            }
            return next;
        });
        setPage(1);
    };

    // Dynamically annotate vacancies against the visitor's own filter settings (if enabled)
    const evaluatedVacancies = useMemo(
        () =>
            data.vacancies.map((v) => ({
                ...v,
                visitor_eligibility: evaluateVacancyForVisitor(v, visitorElig),
            })),
        [data.vacancies, visitorElig]
    );

    const overview = useMemo(
        () => computeGovtOverview(evaluatedVacancies, data.tracking),
        [evaluatedVacancies, data.tracking]
    );

    const visible = useMemo(() => {
        const filtered = applyGovtFilters(evaluatedVacancies, filters, data.tracking);
        return sortGovtVacancies(filtered, filters.order_by);
    }, [evaluatedVacancies, filters, data.tracking]);

    const pages = Math.max(1, Math.ceil(visible.length / GOVT_PAGE_SIZE));
    const current = Math.min(page, pages);
    const items = visible.slice((current - 1) * GOVT_PAGE_SIZE, current * GOVT_PAGE_SIZE);
    const activeCount = countGovtActiveFilters(filters);

    const patch = (changes) => {
        setFilters((f) => ({ ...f, ...changes }));
        setPage(1);
    };

    const handleUpdateTracking = async (vacancyKey, trackingPatch) => {
        const updated = await updateGovtTracking(vacancyKey, trackingPatch);
        setData((d) => ({
            ...d,
            tracking: { ...d.tracking, [vacancyKey]: updated },
        }));
    };

    const handleSaveProfile = async (nextProfile) => {
        const saved = await updateGovtProfile(nextProfile);
        setData((d) => ({ ...d, profile: saved }));
        refresh();
    };

    const activeDetail = selectedVacancy
        ? evaluatedVacancies.find((v) => v.vacancy_key === selectedVacancy.vacancy_key) ||
          selectedVacancy
        : null;

    return (
        <div className="grid min-h-0 flex-1 grid-cols-1 md:grid-cols-[270px_1fr]">
            <div className="hidden min-h-0 md:block">
                <GovtFilterPanel
                    filters={filters}
                    patch={patch}
                    visitorElig={visitorElig}
                    onUpdateVisitorElig={updateVisitorElig}
                    onReset={() => patch(DEFAULT_GOVT_FILTERS)}
                    activeCount={activeCount}
                    savedCount={overview.saved_jobs}
                />
            </div>

            {mobileFiltersOpen && (
                <div className="fixed inset-0 z-50 bg-black/75 md:hidden">
                    <div className="h-full w-80 max-w-full overflow-y-auto bg-zinc-950">
                        <GovtFilterPanel
                            filters={filters}
                            patch={patch}
                            visitorElig={visitorElig}
                            onUpdateVisitorElig={updateVisitorElig}
                            onReset={() => patch(DEFAULT_GOVT_FILTERS)}
                            onClose={() => setMobileFiltersOpen(false)}
                            activeCount={activeCount}
                            savedCount={overview.saved_jobs}
                        />
                    </div>
                </div>
            )}

            <main className="min-h-0 overflow-y-auto px-4 pb-16 pt-4">
                <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                    <div className="flex flex-wrap items-center gap-2">
                        <button
                            type="button"
                            onClick={() => setMobileFiltersOpen(true)}
                            className="rounded-lg bg-zinc-900 px-3 py-1.5 text-xs font-medium text-zinc-200 ring-1 ring-inset ring-zinc-800 md:hidden"
                        >
                            Filters {activeCount > 0 ? `(${activeCount})` : ""}
                        </button>
                        <button
                            type="button"
                            onClick={() => updateVisitorElig({ enabled: !visitorElig.enabled })}
                            className={`rounded-lg px-3 py-1.5 text-xs font-medium ring-1 ring-inset ${
                                visitorElig.enabled
                                    ? "bg-emerald-500/15 text-emerald-200 ring-emerald-500/40"
                                    : "bg-zinc-900 text-zinc-300 ring-zinc-800 hover:bg-zinc-800"
                            }`}
                        >
                            {visitorElig.enabled
                                ? "My Eligibility Check: ON"
                                : "My Eligibility Check: OFF"}
                        </button>
                        <button
                            type="button"
                            onClick={() => setSourcesOpen(true)}
                            className="rounded-lg bg-zinc-900 px-3 py-1.5 text-xs font-medium text-zinc-200 ring-1 ring-inset ring-zinc-800 hover:bg-zinc-800"
                        >
                            Sources &amp; Scrape ({data.sources.length || 38})
                        </button>
                        <button
                            type="button"
                            onClick={() => setProfileOpen(true)}
                            className="rounded-lg bg-zinc-900 px-2.5 py-1.5 text-xs text-zinc-400 ring-1 ring-inset ring-zinc-800 hover:text-zinc-200"
                        >
                            API Profile
                        </button>
                        <button
                            type="button"
                            onClick={refresh}
                            className="rounded-lg bg-zinc-900 px-2.5 py-1.5 text-xs text-zinc-400 ring-1 ring-inset ring-zinc-800 hover:text-zinc-200"
                        >
                            Refresh
                        </button>
                    </div>

                    <div className="flex flex-wrap items-center gap-1.5">
                        {GOVT_SORTS.map(([val, lbl]) => (
                            <button
                                key={val}
                                type="button"
                                onClick={() => patch({ order_by: val })}
                                className={`rounded-lg px-2.5 py-1.5 text-xs font-medium ring-1 ring-inset ${
                                    filters.order_by === val
                                        ? "bg-zinc-100 text-zinc-900 ring-zinc-100"
                                        : "bg-zinc-900 text-zinc-400 ring-zinc-800 hover:text-zinc-200"
                                }`}
                            >
                                {lbl}
                            </button>
                        ))}
                    </div>
                </div>

                {/* Dashboard Overview Metrics */}
                <div className="mb-4 grid grid-cols-2 gap-2 sm:grid-cols-4 lg:grid-cols-7">
                    <Metric
                        label="Total Discovered"
                        value={overview.total_discovered}
                        onClick={() => patch(DEFAULT_GOVT_FILTERS)}
                    />
                    <Metric
                        label="New Today"
                        value={overview.new_today}
                        tone="text-emerald-300"
                        onClick={() => patch({ order_by: "recently_discovered" })}
                    />
                    <Metric
                        label="Apps Open"
                        value={overview.applications_open}
                        onClick={() => patch({ application_status: ["open", "closing_soon"] })}
                    />
                    {visitorElig.enabled ? (
                        <>
                            <Metric
                                label="Eligible Now"
                                value={overview.eligible_now}
                                tone="text-emerald-400"
                                onClick={() => patch({ eligibility: ["eligible_now"] })}
                            />
                            <Metric
                                label="Potentially Eligible"
                                value={overview.potentially_eligible}
                                tone="text-sky-300"
                                onClick={() => patch({ eligibility: ["potentially_eligible"] })}
                            />
                        </>
                    ) : (
                        <>
                            <Metric
                                label="Technical / Engg"
                                value={overview.technical}
                                tone="text-sky-300"
                                onClick={() => patch({ technical_only: true })}
                            />
                            <Metric
                                label="10th / 12th / Diploma"
                                value={overview.entry_12th_diploma}
                                tone="text-violet-300"
                                onClick={() => patch({ education: ["10th", "12th", "diploma"] })}
                            />
                        </>
                    )}
                    <Metric
                        label="Closing Soon"
                        value={overview.closing_soon}
                        tone="text-red-300"
                        onClick={() => patch({ application_status: ["closing_soon"] })}
                    />
                    <Metric
                        label="Saved Jobs"
                        value={overview.saved_jobs}
                        tone="text-amber-300"
                        onClick={() => patch({ saved_only: !filters.saved_only })}
                    />
                </div>

                <div className="mb-3 flex items-center justify-between text-xs text-zinc-500">
                    <span>
                        {loading
                            ? "Loading government vacancies..."
                            : `${visible.length} of ${overview.total_discovered} vacancies`}
                    </span>
                    {pages > 1 && (
                        <div className="flex items-center gap-2">
                            <button
                                type="button"
                                disabled={current === 1}
                                onClick={() => setPage(current - 1)}
                                className="rounded px-2.5 py-1 ring-1 ring-zinc-800 disabled:opacity-30"
                            >
                                ←
                            </button>
                            <span className="font-mono">
                                {current}/{pages}
                            </span>
                            <button
                                type="button"
                                disabled={current >= pages}
                                onClick={() => setPage(current + 1)}
                                className="rounded px-2.5 py-1 ring-1 ring-zinc-800 disabled:opacity-30"
                            >
                                →
                            </button>
                        </div>
                    )}
                </div>

                {!loading && items.length === 0 ? (
                    <div className="rounded-xl border border-zinc-800 bg-zinc-900/30 p-8 text-center">
                        <p className="text-sm text-zinc-300">No government vacancies match these filters.</p>
                        <p className="mt-1 text-xs text-zinc-500">
                            Reset filters or click Sources &amp; Scrape to trigger a live portal scan.
                        </p>
                    </div>
                ) : (
                    <GovtVacancyList
                        vacancies={items}
                        tracking={data.tracking}
                        selectedKey={selectedVacancy?.vacancy_key}
                        onSelect={(v) => setSelectedVacancy(v)}
                        onToggleSave={(v) => {
                            const cur = data.tracking[v.vacancy_key]?.saved ?? false;
                            handleUpdateTracking(v.vacancy_key, { saved: !cur });
                        }}
                    />
                )}
            </main>

            {activeDetail && (
                <GovtVacancyDetail
                    vacancy={activeDetail}
                    tracking={data.tracking[activeDetail.vacancy_key]}
                    visitorEligEnabled={visitorElig.enabled}
                    onEnableVisitorElig={() => updateVisitorElig({ enabled: true })}
                    onClose={() => setSelectedVacancy(null)}
                    onUpdateTracking={handleUpdateTracking}
                />
            )}

            {profileOpen && data.profile && (
                <GovtProfileModal
                    profile={data.profile}
                    onSave={handleSaveProfile}
                    onClose={() => setProfileOpen(false)}
                />
            )}

            {sourcesOpen && (
                <GovtSourcesModal
                    sources={data.sources}
                    schedule={data.schedule}
                    origin={data.origin}
                    onTriggerScrape={triggerGovtScrape}
                    onClose={() => setSourcesOpen(false)}
                />
            )}
        </div>
    );
}
