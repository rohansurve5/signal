// Signal dashboard data, read by dashboard.html. Update it with update_dashboard.py.
// The data object below is JSON, written by that script. The prettier-ignore
// line stops code formatters from rewriting it. If a formatter rewrites it anyway (unquoted
// keys, single quotes, trailing commas), the script still reads it and writes JSON back.
// prettier-ignore
window.SIGNAL_DATA = {
  "schema": 1,
  "project": "Example app",
  "updated": "2026-11-08T09:00:00+05:30",
  "journey": {
    "stages": [
      {
        "name": "Idea",
        "state": "done"
      },
      {
        "name": "Plan",
        "state": "done"
      },
      {
        "name": "Design",
        "state": "done"
      },
      {
        "name": "Build",
        "state": "current"
      },
      {
        "name": "Test",
        "state": "todo"
      },
      {
        "name": "Play Store",
        "state": "todo"
      }
    ]
  },
  "now": [
    "Build step 3 of 9: save invoices on the phone so they work offline"
  ],
  "next": [
    "Build step 4: share an invoice as a PDF"
  ],
  "waitingOnYou": [
    "Install the test build on your phone and create one invoice (steps in the last report)"
  ],
  "features": [
    {
      "name": "Create an invoice with items and tax",
      "status": "proven",
      "proof": "tax tests 24/24 pass; widget test creates and saves an invoice"
    },
    {
      "name": "Invoices still open with no internet",
      "status": "claude-says",
      "proof": "built; offline test not written yet"
    },
    {
      "name": "Share an invoice as a PDF",
      "status": "planned",
      "proof": ""
    }
  ],
  "playStore": [
    {
      "item": "Signed release build (AAB) from a clean tree",
      "state": "todo",
      "note": ""
    },
    {
      "item": "Version code raised for this upload",
      "state": "todo",
      "note": ""
    },
    {
      "item": "Crash reporting switched on",
      "state": "todo",
      "note": ""
    },
    {
      "item": "Privacy policy page live",
      "state": "todo",
      "note": ""
    },
    {
      "item": "Data safety form matches what the app collects",
      "state": "todo",
      "note": ""
    },
    {
      "item": "Content rating questionnaire",
      "state": "todo",
      "note": ""
    },
    {
      "item": "Target API level meets the current Play rule",
      "state": "todo",
      "note": ""
    },
    {
      "item": "Store listing: icon, screenshots, descriptions",
      "state": "todo",
      "note": ""
    },
    {
      "item": "Closed test with the required testers",
      "state": "todo",
      "note": "check the current Play Console rule for your account"
    },
    {
      "item": "Ads consent message (only if the app shows ads)",
      "state": "n/a",
      "note": ""
    },
    {
      "item": "In-app products set up (only if the app sells something)",
      "state": "n/a",
      "note": ""
    },
    {
      "item": "Release notes written",
      "state": "todo",
      "note": ""
    }
  ],
  "alerts": {
    "unpushedCommits": 0,
    "uncommittedFiles": 0,
    "branch": "main",
    "remote": "origin/main",
    "gitFactsAt": "2026-11-08T09:00:00+05:30",
    "lastFullCheck": {
      "when": "2026-11-08T09:00:00+05:30",
      "result": "passed",
      "summary": "./verify: analyze clean, 118 tests passed"
    },
    "other": []
  },
  "decisions": [
    {
      "id": "D-001",
      "decision": "All money is stored as whole paise (integers)",
      "date": "2026-11-01"
    }
  ],
  "openQuestions": [
    "Should the free plan limit invoices per month?"
  ]
};
