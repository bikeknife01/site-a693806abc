// Only pairings named by the official guide. Installed talent deltas are excluded.
export const supported = ["aemond", "alicent", "corlys", "criston", "daemon", "rhaenyra"];

export function commanderRoster(catalog, slugs = []) {
  if (!Array.isArray(slugs) || new Set(slugs).size !== slugs.length || slugs.some(id => !supported.includes(id))) {
    throw new Error("commanders must be unique, available slugs from " + supported.join(", "));
  }
  return slugs.map(slug => {
    const { name, traits } = catalog.commanders.find(item => item.slug === slug);
    return { slug, name, traits: traits.map(trait => [trait, new Set(catalog.trait_examples[trait])]) };
  });
}

export function matches(formation, roster, preservation = false) {
  const options = [];
  for (const { slug, name, traits } of roster) {
    const hits = traits.flatMap(([trait, names]) => {
      const dragons = formation.filter(pick => names.has(pick.dragon.name)).map(pick => pick.dragon.name);
      return dragons.length ? [{ trait, dragons }] : [];
    });
    if (!hits.length) continue;
    const context = [];
    if (slug === "aemond" && !preservation && formation.some(pick => pick.tauntCommand)) {
      context.push("Taunt Command can draw attacks for Grudge");
    }
    if (slug === "alicent" && formation.some(pick => pick.lane === "Vanguard" && pick.controls?.length)) {
      context.push("Vanguard Control can trigger Hightower's Beacon");
    }
    if (slug === "criston") {
      const vanguard = formation.find(p => p.lane === "Vanguard")?.dragon.name;
      const trait = hits.find(hit => hit.dragons.includes(vanguard))?.trait;
      if (trait === "Stalwart") context.push("Stalwart Vanguard can reduce enemy Vanguard damage");
      if (trait === "Dominant" && !preservation) context.push("Dominant Vanguard can amplify damage to enemy Vanguard");
    }
    if (slug === "daemon" && !preservation && formation.some(p => p.lane === "Right Flank" && p.dealsFire)) {
      context.push("Right Flank deals Fire damage for No Quarter");
    }
    // Swift Counsel and Heir's Reckoning use an OR condition.
    const full = hits.length === 2 || slug === "rhaenyra";
    const strength = full ? 2 + context.length : 1;
    options.push({ slug, name, hits, context, strength });
  }
  return options.sort((a, b) => b.strength - a.strength || a.slug.localeCompare(b.slug));
}

export function describeCommander(option) {
  if (!option) return "Commander seat empty";
  return [option.name, ...option.hits.map(hit => hit.trait + " (" + hit.dragons.join(", ") + ")"),
    ...option.context, option.slug === "rhaenyra" ? "either trait suffices" : option.strength >= 2 ? "both traits" : "partial match"].join(" · ");
}

export function comparePairings(a, b) {
  const strength = item => item.commander?.strength || 0;
  const strong = item => strength(item) >= 2 && item.troop.positive.length >= 2 ? strength(item) : 0;
  return b.coverage - a.coverage || Number(!!a.troop.disadvantage) - Number(!!b.troop.disadvantage)
    || strong(b) - strong(a)
    || b.score - a.score || strength(b) - strength(a);
}
