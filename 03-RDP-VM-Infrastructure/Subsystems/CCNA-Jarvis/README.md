# CCNA Jarvis

CCNA Jarvis is a testing and performance-tracking subsystem rather than a general conversational memory feature.

## Goal

Use a parsed CCNA question bank to generate repeatable, trackable tests while storing performance in SQLite.

The system should not rely on conversational memory to remember scores.

## Question pool design

The source importer should:

- parse question blocks;
- permanently exclude drag-and-drop questions;
- keep text-only questions for direct bank mode;
- allow exhibit-dependent questions to act as concept seeds for generated text-only questions;
- classify usable questions into CCNA domains and topics.

## Modes

### BANK

Original eligible question-bank items.

### GENERATED

A local model creates an original text-only question from source concepts.

### MIXED

Default blend of bank and generated questions.

## Result tracking

SQLite records:

- question identity;
- domain;
- topic;
- times seen;
- times correct;
- last seen;
- test session;
- user answer;
- correctness.

This enables commands such as:

```text
test Network Access and IP Connectivity, 30 questions
test my weak topics, 15 questions
do not reuse questions from my last three tests
```

## Architecture

```mermaid
flowchart TD
    PDF["Source PDF"] --> PAR["Parser"] --> FIL["Filter<br/>drop drag-and-drop · keep text-only"]
    FIL --> CLS["Domain / topic classifier"] --> DB[("SQLite<br/>history + selection")]
    FIL -.->|"exhibit questions as concept seeds"| GEN
    DB --> QE["Quiz engine"]
    QE --> BANK["BANK<br/>original items"]
    QE --> GEN["GENERATED<br/>local model writes new text-only items"]
    QE --> MIX["MIXED (default)"]
    BANK & GEN & MIX --> RES["Results"]
    RES -->|"times seen · correct · last seen"| DB
    DB -->|"weak-topic weighting"| QE
```

<details><summary>Text version</summary>

```text
SOURCE PDF
    ↓
PARSER
    ↓
FILTER
    ↓
DOMAIN / TOPIC CLASSIFIER
    ↓
SQLITE
    ↓
QUIZ ENGINE
  ↙   ↓   ↘
BANK GENERATED MIXED
    ↓
RESULTS + WEAK-TOPIC WEIGHTING
```

</details>

The deterministic database owns history and selection logic. AI is used for classification and generated-question creation where appropriate.
