/**
 * Client-side filtering, sorting, and dashboard metrics for Govt Jobs Panel.
 */

export const GOVT_PAGE_SIZE = 25;

export const DEFAULT_GOVT_FILTERS = {
    q: "",
    education: [],
    category: [],
    sector: [],
    eligibility: [],
    application_status: [],
    location: "",
    organization: "",
    branch: "",
    recruitment_type: "",
    salary_min: "",
    max_age_limit: "",
    max_experience_years: "",
    closing_within_days: null,
    technical_only: null, // null = all, true = technical, false = non-technical
    saved_only: false,
    hide_not_interested: true,
    order_by: "recently_discovered",
};

export const EDUCATION_OPTIONS = [
    ["10th", "10th Pass"],
    ["12th", "12th Pass"],
    ["diploma", "Diploma"],
    ["any_graduate", "Any Graduate"],
    ["btech", "B.Tech"],
    ["be", "B.E."],
    ["bsc", "B.Sc"],
    ["bca", "BCA"],
    ["mca", "MCA"],
    ["mtech", "M.Tech"],
    ["other", "Other"],
];

export const CATEGORY_OPTIONS = [
    ["ap_govt", "Andhra Pradesh Govt"],
    ["central_govt", "Central Govt"],
    ["other_state", "Other State Govts"],
    ["psu", "PSUs"],
    ["autonomous", "Autonomous Orgs"],
];

export const SECTOR_OPTIONS = [
    ["it_cs", "IT / Computer Science"],
    ["software", "Software Engineering"],
    ["ai_ml", "Artificial Intelligence"],
    ["data_science", "Data Science"],
    ["cybersecurity", "Cybersecurity"],
    ["banking", "Banking"],
    ["railways", "Railways"],
    ["defence", "Defence"],
    ["police", "Police"],
    ["administration", "Administration"],
    ["engineering", "Engineering"],
    ["research", "Research"],
    ["teaching", "Teaching"],
    ["healthcare", "Healthcare"],
    ["clerical", "Clerical"],
    ["other", "Other"],
];

export const ELIGIBILITY_OPTIONS = [
    ["eligible_now", "Eligible now"],
    ["potentially_eligible", "Potentially eligible"],
    ["requires_verification", "Requires verification"],
    ["not_eligible", "Not eligible"],
];

export const APP_STATUS_OPTIONS = [
    ["open", "Applications Open"],
    ["closing_soon", "Closing Soon"],
    ["upcoming", "Upcoming"],
    ["closed", "Closed"],
];

export const GOVT_SORTS = [
    ["relevance", "Relevance"],
    ["recently_discovered", "Recently discovered"],
    ["recently_posted", "Recently posted"],
    ["deadline", "Application deadline"],
    ["salary", "Salary"],
];

export function countGovtActiveFilters(filters) {
    let n = 0;
    for (const [k, v] of Object.entries(filters)) {
        if (k === "order_by" || k === "hide_not_interested") continue;
        const base = DEFAULT_GOVT_FILTERS[k];
        if (Array.isArray(v)) {
            if (v.length) n += 1;
        } else if (v !== base && v !== "") {
            n += 1;
        }
    }
    return n;
}

export function applyGovtFilters(vacancies, filters, tracking = {}) {
    return vacancies.filter((v) => {
        const track = tracking[v.vacancy_key] || {};
        if (filters.saved_only && !track.saved) return false;
        if (filters.hide_not_interested && track.not_interested) return false;

        if (filters.q) {
            const needle = filters.q.toLowerCase();
            const hay = [
                v.title,
                v.organization,
                v.department,
                v.notification_number,
                v.location,
                v.required_specialization,
            ]
                .filter(Boolean)
                .join(" ")
                .toLowerCase();
            if (!hay.includes(needle)) return false;
        }

        if (filters.category.length && !filters.category.includes(v.govt_category)) return false;
        if (filters.sector.length && !filters.sector.includes(v.sector)) return false;
        if (filters.eligibility.length) {
            const st = v.visitor_eligibility?.status;
            if (!st || !filters.eligibility.includes(st)) return false;
        }
        if (filters.application_status.length && !filters.application_status.includes(v.application_status)) {
            return false;
        }

        if (filters.education.length) {
            const quals = (v.educational_qualifications || []).map((q) => q.toLowerCase());
            const ok = filters.education.some(
                (ed) => v.min_qualification === ed || quals.some((q) => q.includes(ed.replace("_", " ")))
            );
            if (!ok) return false;
        }

        if (filters.technical_only !== null && v.is_technical !== filters.technical_only) return false;
        if (filters.location && !(v.location || "").toLowerCase().includes(filters.location.toLowerCase())) {
            return false;
        }
        if (filters.organization && !(v.organization || "").toLowerCase().includes(filters.organization.toLowerCase())) {
            return false;
        }
        if (filters.branch) {
            const b = filters.branch.toLowerCase();
            const hay = `${v.required_specialization || ""} ${v.title || ""} ${v.description || ""}`.toLowerCase();
            if (!hay.includes(b)) return false;
        }
        if (
            filters.recruitment_type &&
            !(v.recruitment_type || "").toLowerCase().includes(filters.recruitment_type.toLowerCase())
        ) {
            return false;
        }
        if (filters.salary_min !== "" && filters.salary_min !== null) {
            const minSal = Number(filters.salary_min);
            if (!Number.isNaN(minSal) && (v.salary_min == null || v.salary_min < minSal)) return false;
        }
        if (filters.max_age_limit !== "" && filters.max_age_limit !== null) {
            const age = Number(filters.max_age_limit);
            if (!Number.isNaN(age) && v.max_age != null && v.max_age < age) return false;
        }
        if (filters.max_experience_years !== "" && filters.max_experience_years !== null) {
            const exp = Number(filters.max_experience_years);
            if (!Number.isNaN(exp) && v.experience_min_years != null && v.experience_min_years > exp) return false;
        }
        if (filters.closing_within_days !== null) {
            if (!v.closing_date) return false;
            const days = Math.ceil((new Date(v.closing_date).getTime() - Date.now()) / 864e5);
            if (days < 0 || days > filters.closing_within_days) return false;
        }
        return true;
    });
}

export function sortGovtVacancies(vacancies, orderBy) {
    const copy = [...vacancies];
    if (orderBy === "relevance") {
        copy.sort((a, b) => (b.relevance_score ?? 0) - (a.relevance_score ?? 0));
    } else if (orderBy === "deadline") {
        copy.sort((a, b) => {
            if (!a.closing_date) return 1;
            if (!b.closing_date) return -1;
            return new Date(a.closing_date) - new Date(b.closing_date);
        });
    } else if (orderBy === "salary") {
        copy.sort((a, b) => (b.salary_min ?? -1) - (a.salary_min ?? -1));
    } else if (orderBy === "recently_posted") {
        copy.sort(
            (a, b) =>
                new Date(b.posted_date ?? b.first_discovered_at ?? 0) -
                new Date(a.posted_date ?? a.first_discovered_at ?? 0)
        );
    } else {
        copy.sort((a, b) => new Date(b.first_discovered_at ?? 0) - new Date(a.first_discovered_at ?? 0));
    }
    return copy;
}

export function computeGovtOverview(vacancies, tracking = {}) {
    const todayStart = new Date();
    todayStart.setHours(0, 0, 0, 0);
    let newToday = 0;
    let open = 0;
    let eligibleNow = 0;
    let potentiallyEligible = 0;
    let closingSoon = 0;
    let technical = 0;
    let entry12thDiploma = 0;

    for (const v of vacancies) {
        if (v.first_discovered_at && new Date(v.first_discovered_at) >= todayStart) newToday += 1;
        if (v.application_status === "open" || v.application_status === "closing_soon") open += 1;
        const est = v.visitor_eligibility?.status;
        if (est === "eligible_now") eligibleNow += 1;
        if (est === "potentially_eligible") potentiallyEligible += 1;
        if (v.application_status === "closing_soon") closingSoon += 1;
        if (v.is_technical) technical += 1;
        if (["10th", "12th", "diploma"].includes(v.min_qualification)) entry12thDiploma += 1;
    }

    const saved = Object.values(tracking).filter((t) => t?.saved).length;
    return {
        total_discovered: vacancies.length,
        new_today: newToday,
        applications_open: open,
        eligible_now: eligibleNow,
        potentially_eligible: potentiallyEligible,
        closing_soon: closingSoon,
        technical,
        entry_12th_diploma: entry12thDiploma,
        saved_jobs: saved,
    };
}
