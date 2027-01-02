import type { Trade } from "@/core/api/schemas";
import type { IconName } from "@/components/ui/Icon";

/*
 * The skill catalogue. Every skill maps to a backend trade (TradeEnum), so
 * anything listed here can be posted, registered and matched.
 */

export interface SkillOption {
  id: string;
  label: string;
  trade: Trade;
  /** Everyday words people use for this work ("geyser", "gate"), for free-text search. */
  keywords?: readonly string[];
}

export interface SkillGroup {
  title: string;
  skills: readonly SkillOption[];
}

export const SKILL_GROUPS: readonly SkillGroup[] = [
  {
    title: "Home & building",
    skills: [
      {
        id: "plumber",
        label: "Plumber",
        trade: "PLUMBING",
        keywords: [
          "plumbing",
          "pipe",
          "tap",
          "leak",
          "geyser",
          "toilet",
          "cistern",
          "flush",
          "drain",
          "sink",
          "basin",
          "shower",
          "borehole",
          "jojo",
          "tank",
          "water",
          "mvura",
          "pombi",
          "chimbuzi",
          "amanzi",
        ],
      },
      {
        id: "electrician",
        label: "Electrician",
        trade: "ELECTRICAL",
        keywords: [
          "electrical",
          "wiring",
          "wire",
          "socket",
          "plug",
          "light",
          "switch",
          "power",
          "breaker",
          "tripping",
          "zesa",
          "electric",
          "magetsi",
          "getsi",
          "ugesi",
        ],
      },
      {
        id: "bricklayer",
        label: "Bricklayer",
        trade: "BUILDING",
        keywords: [
          "brick",
          "wall",
          "build",
          "builder",
          "construction",
          "plaster",
          "foundation",
          "durawall",
          "dhaka",
          "chidhinha",
        ],
      },
      {
        id: "tiler",
        label: "Tiler",
        trade: "BUILDING",
        keywords: ["tile", "tiling", "floor", "grout", "porcelain", "ceramic"],
      },
      {
        id: "roof-leak",
        label: "Roof leak repair",
        trade: "BUILDING",
        keywords: ["roof", "roofing", "gutter", "ceiling", "asbestos", "ibr", "denga"],
      },
      {
        id: "painter",
        label: "Painter",
        trade: "BUILDING",
        keywords: ["paint", "painting", "rhinolite", "skim", "skimming", "pendi"],
      },
      {
        id: "welder",
        label: "Welder",
        trade: "WELDING",
        keywords: [
          "welding",
          "weld",
          "gate",
          "sliding",
          "burglar",
          "bars",
          "metal",
          "steel",
          "fabrication",
          "carport",
          "simbi",
        ],
      },
      {
        id: "solar",
        label: "Solar installer",
        trade: "SOLAR",
        keywords: ["solar", "panel", "inverter", "battery", "lithium", "mppt", "backup", "zuva"],
      },
      {
        id: "appliance",
        label: "Appliance repair",
        trade: "APPLIANCE_REPAIR",
        keywords: [
          "fridge",
          "freezer",
          "stove",
          "oven",
          "washing",
          "microwave",
          "appliance",
          "repair",
          "kettle",
          "thermostat",
          "compressor",
        ],
      },
    ],
  },
  {
    title: "Outdoor & farm",
    skills: [
      {
        id: "gardener",
        label: "Gardener",
        trade: "GARDENING",
        keywords: ["garden", "gardening", "hedge", "flowers"],
      },
      {
        id: "grass-cutter",
        label: "Grass cutter",
        trade: "GARDENING",
        keywords: ["grass", "lawn", "mowing", "slashing"],
      },
      {
        id: "tree-cutter",
        label: "Tree cutter",
        trade: "GARDENING",
        keywords: ["tree", "trees", "branches"],
      },
      {
        id: "farm-worker",
        label: "Farm worker",
        trade: "FARM_WORK",
        keywords: ["farm", "farming", "crops", "planting", "harvest"],
      },
      {
        id: "trencher",
        label: "Trencher",
        trade: "TRENCHING",
        keywords: ["trench", "digging", "dig"],
      },
    ],
  },
  {
    title: "Care & household",
    skills: [
      {
        id: "house-help",
        label: "House help",
        trade: "HOUSE_HELP",
        keywords: ["cleaning", "clean", "housework", "maid"],
      },
      {
        id: "laundry",
        label: "Laundry",
        trade: "LAUNDRY",
        keywords: ["washing", "ironing", "clothes"],
      },
      {
        id: "dog-walker",
        label: "Dog walker",
        trade: "DOG_WALKING",
        keywords: ["dog", "dogs", "pets"],
      },
    ],
  },
  {
    title: "Vehicles",
    skills: [
      {
        id: "mechanic",
        label: "Motor mechanic",
        trade: "MECHANIC",
        keywords: ["car", "engine", "vehicle", "service", "motor"],
      },
      {
        id: "panel-beater",
        label: "Panel beater",
        trade: "PANEL_BEATING",
        keywords: ["panel", "dent", "spray", "body"],
      },
      {
        id: "car-washer",
        label: "Car washer",
        trade: "CAR_WASH",
        keywords: ["car", "wash", "valet"],
      },
    ],
  },
];

export const ALL_SKILLS: readonly SkillOption[] = SKILL_GROUPS.flatMap((group) => group.skills);

export function findSkill(id: string | null | undefined): SkillOption | undefined {
  return ALL_SKILLS.find((skill) => skill.id === id);
}

const STOP_WORDS = new Set([
  "and",
  "the",
  "can",
  "fix",
  "for",
  "with",
  "work",
  "jobs",
  "job",
  "do",
  "i",
]);

/** The words in what someone typed that are worth matching ("I fix geysers" → ["geysers"]). */
function searchWords(text: string): string[] {
  return text
    .toLowerCase()
    .split(/[^a-z]+/)
    .filter((word) => word.length >= 3 && !STOP_WORDS.has(word));
}

function skillTerms(skill: SkillOption): string[] {
  return [...skill.label.toLowerCase().split(/\s+/), ...(skill.keywords ?? [])];
}

/** "welding" matches "weld", "geysers" matches "geyser": either may be the other's start. */
function wordMatches(word: string, term: string): boolean {
  return term.startsWith(word) || (term.length >= 4 && word.startsWith(term));
}

/** How many of the typed words point at this skill (0 = not a match). */
function skillScore(skill: SkillOption, words: readonly string[]): number {
  const terms = skillTerms(skill);
  return words.filter((word) => terms.some((term) => wordMatches(word, term))).length;
}

/**
 * Skills matching free text, best first: a single word ("weld") or a
 * whole sentence ("I fix geysers and leaking taps"). Empty text matches
 * nothing — the list stays hidden until someone asks for it.
 */
export function matchSkills(text: string): SkillOption[] {
  const words = searchWords(text);
  if (words.length === 0) return [];
  return ALL_SKILLS.map((skill) => ({ skill, score: skillScore(skill, words) }))
    .filter((entry) => entry.score > 0)
    .sort((a, b) => b.score - a.score)
    .map((entry) => entry.skill);
}

export function searchSkills(query: string): SkillGroup[] {
  if (query.trim() === "") return [...SKILL_GROUPS];
  const matches = new Set(matchSkills(query).map((skill) => skill.id));
  return SKILL_GROUPS.map((group) => ({
    ...group,
    skills: group.skills.filter((skill) => matches.has(skill.id)),
  })).filter((group) => group.skills.length > 0);
}

const TRADE_LABELS: Record<Trade, string> = {
  PLUMBING: "Plumber",
  ELECTRICAL: "Electrician",
  SOLAR: "Solar installer",
  WELDING: "Welder",
  BUILDING: "Builder",
  APPLIANCE_REPAIR: "Appliance repair",
  GARDENING: "Gardener",
  CARPENTRY: "Carpenter",
  PAINTING: "Painter",
  TILING: "Tiler",
  ROOFING: "Roofer",
  GENERAL_MAINTENANCE: "General maintenance",
  FARM_WORK: "Farm worker",
  TRENCHING: "Trencher",
  HOUSE_HELP: "House help",
  LAUNDRY: "Laundry",
  DOG_WALKING: "Dog walker",
  MECHANIC: "Motor mechanic",
  PANEL_BEATING: "Panel beater",
  CAR_WASH: "Car washer",
};

export function tradeLabel(trade: Trade): string {
  return TRADE_LABELS[trade];
}

const TRADE_WORK_LABELS: Record<Trade, string> = {
  PLUMBING: "Plumbing",
  ELECTRICAL: "Electrical",
  SOLAR: "Solar",
  WELDING: "Welding",
  BUILDING: "Building",
  APPLIANCE_REPAIR: "Appliances",
  GARDENING: "Gardening",
  CARPENTRY: "Carpentry",
  PAINTING: "Painting",
  TILING: "Tiling",
  ROOFING: "Roofing",
  GENERAL_MAINTENANCE: "Maintenance",
  FARM_WORK: "Farm work",
  TRENCHING: "Trenching",
  HOUSE_HELP: "House help",
  LAUNDRY: "Laundry",
  DOG_WALKING: "Dog walking",
  MECHANIC: "Mechanics",
  PANEL_BEATING: "Panel beating",
  CAR_WASH: "Car washing",
};

/** "Welding" rather than "Welder" — for filters that describe the work. */
export function tradeWorkLabel(trade: Trade): string {
  return TRADE_WORK_LABELS[trade];
}

const TRADE_ICONS: Record<Trade, IconName> = {
  PLUMBING: "drop",
  ELECTRICAL: "bolt",
  SOLAR: "sun",
  WELDING: "flame",
  BUILDING: "bricks",
  APPLIANCE_REPAIR: "appliance",
  GARDENING: "leaf",
  CARPENTRY: "wrench",
  PAINTING: "home",
  TILING: "bricks",
  ROOFING: "home",
  GENERAL_MAINTENANCE: "wrench",
  FARM_WORK: "leaf",
  TRENCHING: "wrench",
  HOUSE_HELP: "house",
  LAUNDRY: "drop",
  DOG_WALKING: "users",
  MECHANIC: "mechanic",
  PANEL_BEATING: "car",
  CAR_WASH: "car",
};

export function tradeIcon(trade: Trade): IconName {
  return TRADE_ICONS[trade];
}

/** Trades with a skill in the catalogue, offered in pickers and filters. */
export const TRADES: readonly Trade[] = [
  "PLUMBING",
  "ELECTRICAL",
  "SOLAR",
  "WELDING",
  "BUILDING",
  "APPLIANCE_REPAIR",
  "GARDENING",
  "FARM_WORK",
  "TRENCHING",
  "HOUSE_HELP",
  "LAUNDRY",
  "DOG_WALKING",
  "MECHANIC",
  "PANEL_BEATING",
  "CAR_WASH",
];

/**
 * Prefix the specific skill when it is narrower than the backend trade
 * ("Tiler" → BUILDING), so the worker still sees exactly what's needed.
 */
export function describeWithSkill(skill: SkillOption, description: string): string {
  const text = description.trim();
  if (TRADE_LABELS[skill.trade] === skill.label) {
    return text;
  }
  return `${skill.label}: ${text}`;
}

/**
 * Predicts selectable skills while the user is typing in "Who do you want?",
 * including short prefixes ("pl" -> Plumber) and everyday words ("geyser" -> Plumber).
 */
export function predictSkills(query: string): SkillOption[] {
  const q = query.trim().toLowerCase();
  if (q === "") return [];

  const byPrefix = ALL_SKILLS.filter((skill) => skill.label.toLowerCase().startsWith(q));
  const byLabel = ALL_SKILLS.filter(
    (skill) => !byPrefix.includes(skill) && skill.label.toLowerCase().includes(q),
  );
  const byKeyword = ALL_SKILLS.filter(
    (skill) =>
      !byPrefix.includes(skill) &&
      !byLabel.includes(skill) &&
      (skill.keywords ?? []).some((kw) => kw.startsWith(q) || (q.length >= 3 && kw.includes(q))),
  );
  const byFreeText = matchSkills(query).filter(
    (skill) => !byPrefix.includes(skill) && !byLabel.includes(skill) && !byKeyword.includes(skill),
  );

  return [...byPrefix, ...byLabel, ...byKeyword, ...byFreeText].slice(0, 6);
}

/**
 * Combines an existing picked skill with an optional write-in on top of it,
 * or resolves a pure write-in to the closest backend trade.
 */
export function composeSkillWithWriteIn(
  baseSkill: SkillOption | null,
  writeIn: string,
): SkillOption | null {
  const trimmed = writeIn.trim();
  if (baseSkill !== null) {
    if (trimmed === "" || trimmed.toLowerCase() === baseSkill.label.toLowerCase()) {
      return baseSkill;
    }
    return {
      id: baseSkill.id,
      label: `${baseSkill.label} — ${trimmed}`,
      trade: baseSkill.trade,
    };
  }
  if (trimmed === "") return null;

  const exact = ALL_SKILLS.find((skill) => skill.label.toLowerCase() === trimmed.toLowerCase());
  if (exact) return exact;

  const matched = predictSkills(trimmed)[0];
  return {
    id: matched?.id ?? "custom",
    label: trimmed,
    trade: matched?.trade ?? "BUILDING",
  };
}
