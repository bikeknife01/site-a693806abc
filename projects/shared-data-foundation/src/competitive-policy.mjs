// Bind both consumers to the same canonical rules without requiring Node in the browser.
export function createCompetitivePolicy(policy) {
  const threshold = policy?.auto_endgame_threshold;
  const exceptions = policy?.reviewed_rare_exceptions;
  if (!["auto", "endgame", "unrestricted"].includes(policy?.default_context)
      || ![threshold?.minimum_owned_dragons_at_or_above_threshold, threshold?.minimum_level, threshold?.minimum_star_rank]
        .every(value => Number.isInteger(value) && value > 0)
      || !Array.isArray(exceptions) || !exceptions.every(item => typeof item?.dragon_slug === "string" && item.dragon_slug)) {
    throw new Error("Invalid competitive eligibility rules.");
  }
  const reviewedSlugs = new Set(exceptions.map(item => item.dragon_slug));

  function competitiveContext(input, roster, objective) {
    const requested = String(input.competitive_context || policy.default_context).toLowerCase();
    if (!["auto", "endgame", "unrestricted"].includes(requested)) throw new Error("competitive_context must be auto, endgame, or unrestricted.");
    const matureDragonCount = roster.filter(entry => entry.level >= threshold.minimum_level && entry.stars >= threshold.minimum_star_rank).length;
    const resolved = requested === "auto"
      ? matureDragonCount >= threshold.minimum_owned_dragons_at_or_above_threshold ? "endgame" : "unrestricted"
      : requested;
    return {
      requested,
      resolved,
      inference: requested === "auto" ? {
        mature_dragon_count: matureDragonCount,
        minimum_owned_dragons: threshold.minimum_owned_dragons_at_or_above_threshold,
        minimum_level: threshold.minimum_level,
        minimum_star_rank: threshold.minimum_star_rank,
      } : null,
      allow_unproven_rare: Boolean(input.allow_unproven_rare),
      siege_scoped: ["poi", "siege"].includes(String(objective).toLowerCase().replaceAll("-", "_").replaceAll(" ", "_")),
    };
  }

  function competitiveViability(result, context) {
    const rare = result.formation.filter(pick => pick.dragon.rarity_tier === "Rare");
    const reviewed = rare.filter(pick => reviewedSlugs.has(pick.dragon.slug));
    const unsupported = rare.filter(pick => !reviewedSlugs.has(pick.dragon.slug));
    const siegeException = context.competitive.siege_scoped || result.troop.troop === "Siege";
    const gateActive = context.competitive.resolved === "endgame" && !context.competitive.allow_unproven_rare && !siegeException;
    const qualified = !gateActive || unsupported.length === 0;
    return {
      qualified,
      context: context.competitive.resolved,
      requested_context: context.competitive.requested,
      gate_applied: gateActive,
      allow_unproven_rare: context.competitive.allow_unproven_rare,
      siege_exception_applied: siegeException && rare.length > 0,
      reviewed_rare_exceptions: reviewed.map(pick => pick.dragon.name),
      unsupported_rare_dragons: unsupported.map(pick => pick.dragon.name),
      reason: qualified ? unsupported.length ? "Rare use is permitted by the selected context or explicit override." : "No unsupported Rare dragon is used." : `Endgame ordinary-combat policy does not qualify: ${unsupported.map(pick => pick.dragon.name).join(", ")}.`,
    };
  }

  return { competitiveContext, competitiveViability };
}
