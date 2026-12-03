export const CANONICAL_TEAMS = [
  "Chennai Super Kings",
  "Deccan Chargers",
  "Delhi Capitals",
  "Gujarat Lions",
  "Gujarat Titans",
  "Kochi Tuskers Kerala",
  "Kolkata Knight Riders",
  "Lucknow Super Giants",
  "Mumbai Indians",
  "Pune Warriors India",
  "Punjab Kings",
  "Rajasthan Royals",
  "Rising Pune Supergiant",
  "Royal Challengers Bengaluru",
  "Sunrisers Hyderabad",
] as const;

export const DEFAULT_VENUES = [
  "Wankhede Stadium, Mumbai",
  "M Chinnaswamy Stadium, Bengaluru",
  "MA Chidambaram Stadium, Chepauk, Chennai",
  "Eden Gardens, Kolkata",
  "Narendra Modi Stadium, Ahmedabad",
  "Arun Jaitley Stadium, Delhi",
  "Rajiv Gandhi International Stadium, Hyderabad",
  "Sawai Mansingh Stadium, Jaipur",
  "IS Bindra Stadium, Mohali",
  "Ekana Cricket Stadium, Lucknow",
];

export interface TeamTheme {
  short: string;
  color: string;
}

export const TEAM_THEMES: Record<string, TeamTheme> = {
  "Chennai Super Kings": { short: "CSK", color: "#EAB308" },
  "Deccan Chargers": { short: "DC*", color: "#64748B" },
  "Delhi Capitals": { short: "DC", color: "#2563EB" },
  "Gujarat Lions": { short: "GL", color: "#EA580C" },
  "Gujarat Titans": { short: "GT", color: "#0F766E" },
  "Kochi Tuskers Kerala": { short: "KTK", color: "#9333EA" },
  "Kolkata Knight Riders": { short: "KKR", color: "#7C3AED" },
  "Lucknow Super Giants": { short: "LSG", color: "#0284C7" },
  "Mumbai Indians": { short: "MI", color: "#1D4ED8" },
  "Pune Warriors India": { short: "PWI", color: "#0D9488" },
  "Punjab Kings": { short: "PBKS", color: "#DC2626" },
  "Rajasthan Royals": { short: "RR", color: "#DB2777" },
  "Rising Pune Supergiant": { short: "RPS", color: "#A21CAF" },
  "Royal Challengers Bengaluru": { short: "RCB", color: "#B91C1C" },
  "Sunrisers Hyderabad": { short: "SRH", color: "#F97316" },
};

export function getTeamTheme(team: string): TeamTheme {
  return TEAM_THEMES[team] ?? { short: team.slice(0, 3).toUpperCase(), color: "#3B82F6" };
}
