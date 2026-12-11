const escapeHtml = value => String(value ?? "").replace(/[&<>"']/g, char => ({
  "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
})[char]);

export async function loadClientAbilities() {
  const response = await fetch("data/dragon_ability_catalog.json");
  if (!response.ok) throw new Error(`Client ability catalog ${response.status}`);
  return response.json();
}

export function configuredAbility(catalog, dragonKey, abilityId) {
  const templateKey = abilityId?.split(":").at(-1);
  return catalog.dragons[dragonKey]?.abilities[templateKey];
}

export function configuredDescription(ability) {
  return ability?.detailed_description?.display_text || ability?.description?.display_text;
}

export function configuredAbilityLink(dragonKey, abilityId) {
  return `../encyclopedia/#/dragons/${encodeURIComponent(dragonKey)}?ability=${encodeURIComponent(abilityId)}`;
}

const definition = (catalog, ref) => ref && catalog.definitions[ref.table]?.[ref.key];
const label = value => String(value).replace(/([a-z])([A-Z])/g, "$1 $2");

function abilityVariants(ability) {
  return [...new Map([...(ability.ability_levels || []), ...ability.ability_ranks]
    .filter(ref => ref && !ref.status && ref.key !== "ability_null").map(ref => [ref.key, ref])).values()];
}

export function configuredSearchTerms(catalog, ability) {
  return abilityVariants(ability).flatMap(ref => {
    const fields = definition(catalog, ref)?.fields;
    return [ref.key, label(fields?.TriggerType ?? ""), ...(fields?.EffectGroups || []).flatMap(group => {
      const config = definition(catalog, group)?.fields;
      const target = definition(catalog, config?.TargeterDef)?.fields;
      return [label(config?.ActCheckType ?? ""), label(target?.TargetType ?? ""), label(target?.TargetRange ?? ""),
        ...(config?.Effects || []).flatMap(effect => {
          const config = definition(catalog, effect)?.fields;
          return [label(config?.DamageType ?? ""), label(config?.Behaviour ?? ""),
            ...(config?.AbilityLabelDefs || []).map(ref => definition(catalog, ref)?.localized_name?.display_text)];
        })];
    })];
  });
}

function valueLabel(value) {
  if (value === null) return "Empty reference";
  if (Array.isArray(value)) return value.map(valueLabel).join(", ");
  if (typeof value === "object") {
    if (value.key) return value.status ? `${value.key} (unresolved)` : value.key;
    if (value.unmapped_enum_value) return `Enum value ${value.unmapped_enum_value}`;
    return `Wire type ${value.wire_type}`;
  }
  return String(value);
}

function progressionDetails(catalog, ref) {
  const progression = definition(catalog, ref);
  if (!progression) return "";
  if (progression.status === "configured_double_table") return ` · entries ${progression.values.join(", ")}`;
  const source = progression.fields?.ProgressionDef;
  if (source) {
    const sourceType = progression.fields.AbilityProgressionSource;
    const slot = progression.fields.DragonAbilitySlotIndex;
    return ` · ${sourceType ?? "source type omitted"}${slot == null ? "" : ` (slot index ${slot})`}${progressionDetails(catalog, source)}`;
  }
  return progression.status === "unsupported_subtype" ? " · unsupported progression subtype" : "";
}

function fieldsList(catalog, fields) {
  const entries = Object.entries(fields).filter(([name]) => !["Id", "EffectGroups", "Effects"].includes(name));
  if (!entries.length) return "";
  return `<dl class="facts">${entries.map(([name, value]) => {
    const progression = /(Progression|ProgressionWithSource)$/.test(name) ? progressionDetails(catalog, value) : "";
    return `<div><dt>${escapeHtml(label(name))}</dt><dd>${escapeHtml(valueLabel(value) + progression)}</dd></div>`;
  }).join("")}</dl>`;
}

function supportingDefinition(catalog, ref) {
  const fields = definition(catalog, ref)?.fields;
  if (!fields) return "";
  return `<details><summary>${escapeHtml(ref.key)}</summary>${fieldsList(catalog, fields)}</details>`;
}

export function renderConfiguredAbility(catalog, ability) {
  if (!ability) return "<p>Client configuration is unavailable for this ability.</p>";
  const description = configuredDescription(ability);
  const variants = abilityVariants(ability).map(ref => {
    const fields = definition(catalog, ref)?.fields || {};
    const groups = (fields.EffectGroups || []).map((group, index) => {
      if (!group) return "";
      const config = definition(catalog, group)?.fields || {};
      const target = definition(catalog, config.TargeterDef)?.fields;
      const support = [config.TargeterDef, target?.PreSelectionFilterCondition,
        target?.PostSelectionFilterCondition, ...(target?.Prioritizers || [])];
      const summary = [config.ActCheckType, target?.TargetType, target?.TargetRange]
        .filter(value => typeof value === "string").map(label).join(" · ");
      return `<details class="normalized"><summary>Effect group ${index + 1}${summary ? ` · ${escapeHtml(summary)}` : ""}</summary>
        <p class="source-path">${escapeHtml(group.key)}</p>${fieldsList(catalog, config)}
        ${support.filter(Boolean).map(item => supportingDefinition(catalog, item)).join("")}
        ${(config.Effects || []).filter(Boolean).map(item => supportingDefinition(catalog, item)).join("")}
      </details>`;
    }).join("");
    return `<details><summary>${escapeHtml(ref.key)}</summary>${fieldsList(catalog, fields)}${groups}</details>`;
  }).join("");
  return `<div class="exact-block"><span class="exact-label">Client files only · ${escapeHtml(catalog.metadata.client_version)} localization</span>
    <p class="client-template">${escapeHtml(description || "Localized template unavailable")}</p>
    ${description?.includes("{") ? "<p class=\"panel-note\">Braced fields depend on client configuration or progression.</p>" : ""}</div>
    <div class="client-configuration"><p class="panel-note">Configured ability and effect groups</p>${variants}</div>`;
}
