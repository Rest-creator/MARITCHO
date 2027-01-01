import nextCoreWebVitals from "eslint-config-next/core-web-vitals";
import nextTypescript from "eslint-config-next/typescript";

/*
 * Module boundaries (ADR-015). Dependencies point one way:
 *   app (routes) -> features -> core / components
 * and the admin side and the customer side never import each other.
 */
function boundary(files, groups, message) {
  return {
    files,
    rules: { "no-restricted-imports": ["error", { patterns: [{ group: groups, message }] }] },
  };
}

const config = [
  ...nextCoreWebVitals,
  ...nextTypescript,
  {
    rules: {
      "no-console": ["error", { allow: ["warn", "error"] }],
      "@typescript-eslint/no-explicit-any": "error",
      "@typescript-eslint/consistent-type-imports": "error",
    },
  },
  boundary(
    ["src/core/**", "src/components/**"],
    ["@/features/**", "@/app/**", "@/server/**"],
    "Shared code must not depend on a feature, a route or the server.",
  ),
  boundary(
    ["src/server/**"],
    ["@/features/**", "@/app/**", "@/components/**"],
    "Server code must not depend on screens.",
  ),
  boundary(
    ["src/features/**"],
    ["@/app/**", "@/server/**", "@/features/admin/**"],
    "Features must not depend on routes, the server or the admin side.",
  ),
  boundary(
    ["src/features/admin/**"],
    [
      "@/app/**",
      "@/server/**",
      "@/features/*",
      "@/features/*/**",
      "!@/features/admin",
      "!@/features/admin/**",
    ],
    "The admin side may use core and components, not customer features.",
  ),
  boundary(
    ["src/app/(public)/**", "src/app/(customer)/**"],
    ["@/features/admin/**"],
    "Only routes under (staff) may use the admin side.",
  ),
  {
    ignores: [".next/**", "node_modules/**", "coverage/**", "next-env.d.ts", "public/sw.js"],
  },
];

export default config;
