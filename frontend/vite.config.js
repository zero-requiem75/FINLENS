import { defineConfig } from "vite";
import { readFileSync, writeFileSync } from "node:fs";
export default defineConfig({
  build: {
    lib: {
      entry: "Explorer.tsx",
      name: "Finlens",
      formats: ["iife"],
      fileName: () => "explorer.js",
    },
    outDir: "build",
    sourcemap: false,
  },
  define: { "process.env.NODE_ENV": JSON.stringify("production") },
  plugins: [
    {
      name: "licenses",
      closeBundle() {
        const names = [
          "react",
          "react-dom",
          "scheduler",
          "echarts",
          "zrender",
          "tslib",
        ];
        writeFileSync(
          "build/LICENSES.txt",
          names
            .map(
              (name) =>
                name +
                "\n" +
                readFileSync(
                  "node_modules/" +
                    name +
                    "/" +
                    (name === "tslib" ? "LICENSE.txt" : "LICENSE"),
                  "utf8",
                ),
            )
            .join("\n\n") +
            readFileSync("node_modules/echarts/licenses/LICENSE-d3", "utf8") +
            readFileSync("node_modules/echarts/NOTICE", "utf8") +
            readFileSync("node_modules/tslib/CopyrightNotice.txt", "utf8"),
        );
      },
    },
  ],
});
