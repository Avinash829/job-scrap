/**
 * Client-side transparent Eligibility & Relevance evaluator.
 * Evaluates vacancies dynamically against whichever profile the visitor chooses
 * in filters (so public visitors never see hardcoded personal verdicts).
 */

const COMPLETED_RANK = {
    "10th": 1,
    "12th": 2,
    diploma: 3,
    bca: 4,
    bsc: 4,
    any_graduate: 4,
    be: 5,
    btech: 5,
    mca: 6,
    mtech: 6,
    other: 0,
};

const GRADUATE_LEVELS = new Set(["any_graduate", "btech", "be", "bsc", "bca"]);
const PG_LEVELS = new Set(["mtech", "mca"]);

const OTHER_ONLY_BRANCH =
    /\b(mbbs|bds|bams|bhms|nursing|staff\s+nurse|pharmac(?:y|ist)|veterinary|ll\.?b|law\s+graduate|chartered\s+accountant|civil\s+engineering|mechanical\s+engineering|chemical\s+engineering|metallurgy|mining|agriculture|horticulture|b\.?ed\b|d\.?el\.?ed)\b/i;

export const USER_QUAL_PRESETS = [
    ["10th", "10th Pass"],
    ["12th", "12th Pass / Intermediate"],
    ["diploma", "Diploma"],
    ["final_year_btech", "Pursuing B.Tech / B.E. (Final Year)"],
    ["btech", "Completed B.Tech / B.E."],
    ["any_graduate", "Any Graduate"],
    ["mtech", "M.Tech / MCA"],
];

export const DEFAULT_USER_ELIGIBILITY = {
    enabled: false,
    qualification_mode: "final_year_btech",
    graduation_year: 2027,
    branch: "Computer Science",
    domicile_state: "Andhra Pradesh",
    experience_years: 0,
    age: "",
};

function branchMatches(specText, userBranch) {
    if (!specText || !userBranch) return true;
    const s = specText.toLowerCase();
    const b = userBranch.toLowerCase().trim();
    if (!b || b === "any") return true;
    if (/\b(all\s+branches|any\s+(?:engineering|discipline|graduate))\b/i.test(s)) return true;

    const isCS = /computer|cse|\bcs\b|\bit\b|information\s+tech|software|ai|data/i.test(b);
    if (isCS) {
        return /\b(computer\s+science|cse|cs|information\s+technology|it|software|artificial\s+intelligence|data\s+science)\b/i.test(
            s
        );
    }
    return s.includes(b);
}

export function evaluateVacancyForVisitor(vacancy, cfg) {
    if (!cfg?.enabled) {
        return {
            status: null,
            reasons: [],
            missing_info: [],
        };
    }

    const reasons = [];
    const missing = [];
    let hardIneligible = false;
    let needsVerification = false;
    let potentiallyEligible = false;

    // 1. Experience
    const userExp = Number(cfg.experience_years) || 0;
    if (vacancy.experience_min_years != null && vacancy.experience_min_years > userExp) {
        hardIneligible = true;
        reasons.push(
            `Requires ${vacancy.experience_min_years}+ yrs experience (you set ${userExp} yrs).`
        );
    }

    // 2. Specialization / Branch
    const blob = [
        vacancy.title,
        vacancy.required_degree,
        vacancy.required_specialization,
        ...(vacancy.educational_qualifications || []),
    ]
        .filter(Boolean)
        .join(" ");

    if (OTHER_ONLY_BRANCH.test(blob) && !branchMatches(blob, cfg.branch)) {
        hardIneligible = true;
        reasons.push("Targets a different specialization / professional discipline.");
    } else if (vacancy.required_specialization && !branchMatches(vacancy.required_specialization, cfg.branch)) {
        hardIneligible = true;
        reasons.push(
            `Requires specialization (${vacancy.required_specialization}) outside ${cfg.branch || "your branch"}.`
        );
    }

    // 3. Education & Final-Year Cutoff
    const minQ = vacancy.min_qualification;
    const isFinalYear = cfg.qualification_mode === "final_year_btech";
    const completedLevel = isFinalYear ? "12th" : cfg.qualification_mode;
    const userRank = COMPLETED_RANK[completedLevel] ?? 2;
    const gradYear = Number(cfg.graduation_year) || 2027;

    if (!minQ) {
        needsVerification = true;
        missing.push("Required educational qualification not stated; verify notification PDF.");
    } else if (minQ === "10th" || minQ === "12th") {
        if (userRank >= COMPLETED_RANK[minQ]) {
            reasons.push(`Your qualification meets the ${minQ} requirement.`);
        } else {
            hardIneligible = true;
            reasons.push(`Requires ${minQ} qualification.`);
        }
    } else if (minQ === "diploma") {
        if (completedLevel === "diploma" || userRank >= 5) {
            reasons.push("Matches Diploma / Engineering requirement.");
        } else {
            needsVerification = true;
            missing.push("Verify if your current qualification is accepted in lieu of Diploma.");
        }
    } else if (PG_LEVELS.has(minQ)) {
        if (userRank >= 6) {
            reasons.push(`Completed PG qualification meets ${minQ.toUpperCase()}.`);
        } else if (
            (vacancy.educational_qualifications || []).some((q) =>
                /b\.?\s*tech|b\.?\s*e\.?|graduate/i.test(q)
            )
        ) {
            needsVerification = true;
            missing.push("Notification lists both UG and PG options; verify post-wise rules.");
        } else {
            hardIneligible = true;
            reasons.push(`Requires postgraduate qualification (${minQ.toUpperCase()}).`);
        }
    } else if (GRADUATE_LEVELS.has(minQ)) {
        if (userRank >= COMPLETED_RANK[minQ]) {
            reasons.push("Completed degree satisfies the graduate requirement.");
        } else if (isFinalYear) {
            const expectedGrad = new Date(Date.UTC(gradYear, 5, 30));
            const cutoff = vacancy.qualification_cutoff_date
                ? new Date(vacancy.qualification_cutoff_date)
                : null;
            if (vacancy.final_year_eligible === false) {
                hardIneligible = true;
                reasons.push("Notification explicitly excludes final-year / appearing students.");
            } else if (vacancy.final_year_eligible === true) {
                if (cutoff && cutoff < expectedGrad) {
                    hardIneligible = true;
                    reasons.push(
                        `Degree completion cutoff (${cutoff.toLocaleDateString("en-IN", {
                            day: "numeric",
                            month: "short",
                            year: "numeric",
                        })}) precedes ${gradYear} graduation.`
                    );
                } else if (cutoff) {
                    potentiallyEligible = true;
                    reasons.push(`Final-year students allowed; cutoff fits ${gradYear} batch.`);
                } else {
                    potentiallyEligible = true;
                    reasons.push("Final-year / appearing students allowed.");
                    missing.push(`Verify qualification cutoff date matches ${gradYear} graduation.`);
                }
            } else if (cutoff) {
                if (cutoff >= expectedGrad) {
                    potentiallyEligible = true;
                    reasons.push(`Cutoff date fits ${gradYear} graduation.`);
                } else {
                    hardIneligible = true;
                    reasons.push(`Degree must be completed before ${gradYear} graduation.`);
                }
            } else {
                potentiallyEligible = true;
                needsVerification = true;
                reasons.push(`Degree required; you selected ${gradYear} final-year.`);
                missing.push("Graduation completion cutoff date must be checked in official PDF.");
            }
        } else {
            hardIneligible = true;
            reasons.push(`Requires graduate degree (${minQ.toUpperCase()}).`);
        }
    }

    // 4. Age Check
    if (vacancy.min_age != null || vacancy.max_age != null) {
        const ageNum = cfg.age !== "" && cfg.age != null ? Number(cfg.age) : null;
        if (ageNum == null || Number.isNaN(ageNum)) {
            missing.push("Verify age against official limits.");
            if (!hardIneligible) needsVerification = true;
        } else {
            if (vacancy.min_age != null && ageNum < vacancy.min_age) {
                hardIneligible = true;
                reasons.push(`Age (${ageNum}) is below minimum (${vacancy.min_age}).`);
            } else if (vacancy.max_age != null && ageNum > vacancy.max_age) {
                hardIneligible = true;
                reasons.push(`Age (${ageNum}) exceeds unreserved limit (${vacancy.max_age}); check category relaxation if applicable.`);
            } else {
                reasons.push(`Age (${ageNum}) fits stated limits.`);
            }
        }
    }

    // 5. State domicile check
    if (vacancy.govt_category === "other_state") {
        needsVerification = true;
        missing.push("Other-state post: verify domicile & regional language requirements.");
    } else if (
        vacancy.govt_category === "ap_govt" &&
        (cfg.domicile_state || "").toLowerCase().includes("andhra")
    ) {
        reasons.push("Matches Andhra Pradesh domicile.");
    }

    let status;
    if (hardIneligible) {
        status = "not_eligible";
    } else if (potentiallyEligible && !needsVerification) {
        status = "potentially_eligible";
    } else if (needsVerification) {
        status =
            potentiallyEligible && missing.length
                ? "potentially_eligible"
                : "requires_verification";
    } else {
        status = "eligible_now";
    }

    return { status, reasons, missing_info: missing };
}
