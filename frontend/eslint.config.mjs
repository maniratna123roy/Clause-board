import js from "@eslint/js";

export default [
  { ignores: [".next/**", "node_modules/**", "src/lib/api/schema.d.ts"] },
  js.configs.recommended,
  {
    languageOptions: {
      ecmaVersion: 2022,
      sourceType: "module",
      globals: {
        window: "readonly",
        document: "readonly",
        console: "readonly",
        fetch: "readonly",
        URLSearchParams: "readonly",
        AbortController: "readonly",
        crypto: "readonly",
        localStorage: "readonly",
        WebSocket: "readonly",
        setTimeout: "readonly",
        clearTimeout: "readonly",
        navigator: "readonly",
        StorageEvent: "readonly",
        CloseEvent: "readonly",
        KeyboardEvent: "readonly",
        RequestInit: "readonly",
        HeadersInit: "readonly",
        FormData: "readonly",
        Response: "readonly",
        process: "readonly",
      },
    },
    rules: {
      "no-console": "error",
      "no-unused-vars": "off",
    },
  },
];
