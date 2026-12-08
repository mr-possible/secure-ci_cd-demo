"missing-nosniff-header" as $rule_id
| map(select(.["template-id"] == $rule_id) | .["matched-at"]) | unique as $routes
| {
    "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
    version: "2.1.0",
    runs: [{
      tool: {driver: {
        name: "Nuclei",
        informationUri: "https://github.com/projectdiscovery/nuclei",
        rules: [{
          id: $rule_id,
          shortDescription: {text: "X-Content-Type-Options header missing"},
          help: {text: "Set X-Content-Type-Options to nosniff on FastAPI responses."},
          defaultConfiguration: {level: "note"},
          properties: {tags: ["security", "external/cwe/cwe-693"]}
        }]
      }},
      originalUriBaseIds: {"%SRCROOT%": {uri: $source_root}},
      results: (if $routes == [] then [] else [{
        ruleId: $rule_id,
        message: {text: "FastAPI responses lack X-Content-Type-Options on \($routes | join(", "))."},
        locations: [{physicalLocation: {
          artifactLocation: {uri: "tickets_api.py", uriBaseId: "%SRCROOT%"},
          region: {startLine: $app_line}
        }}]
      }] end)
    }]
  }
