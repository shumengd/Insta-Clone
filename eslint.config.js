import js from "@eslint/js";

export default [
  {
    ignores: ["node_modules/**", "insta485/static/js/**"],
  },
  {
    files: ["insta485/js/**/*.{js,jsx}", "webpack.config.js"],
    languageOptions: {
      ecmaVersion: "latest",
      sourceType: "module",
      parserOptions: { ecmaFeatures: { jsx: true } },
      globals: {
        console: "readonly",
        document: "readonly",
        fetch: "readonly",
        setInterval: "readonly",
        clearInterval: "readonly",
      },
    },
    rules: {
      ...js.configs.recommended.rules,
      "no-console": "off",
    },
  },
];
