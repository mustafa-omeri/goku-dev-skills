# Diagram Design — Core Guide (45 Visual Types, Connector Rules & Taste Gate)

> Reference extracted from `SKILL.md` for Progressive Disclosure. Load only the section you need.

## 1. Visual-type guide (45)

| If you're showing… | Use | Reference |
|---|---|---|
| Components + connections in one snapshot; nested admin vs traffic scopes | **Architecture** | [type-architecture.md](type-architecture.md) |
| Structural change between synchronized Before / After topologies | **Architecture delta** | [type-architecture-delta.md](type-architecture-delta.md) |
| Legacy IT landscape by phase or department (*before* state) | **IT current-state** | [type-it-state.md](type-it-state.md) |
| Decision logic with branches | **Flowchart** | [type-flowchart.md](type-flowchart.md) |
| Time-ordered messages between actors | **Sequence** | [type-sequence.md](type-sequence.md) |
| States + transitions + guards | **State machine** | [type-state.md](type-state.md) |
| Entities + fields + relationships | **ER / data model** | [type-er.md](type-er.md) |
| Events positioned in time | **Timeline** | [type-timeline.md](type-timeline.md) |
| Cross-functional process with handoffs | **Swimlane** | [type-swimlane.md](type-swimlane.md) |
| Two-axis positioning / prioritization | **Quadrant** | [type-quadrant.md](type-quadrant.md) |
| Multiple entities scored across 3–5 quantitative criteria | **Radar / Spider** | [type-radar.md](type-radar.md) |
| One quantitative series across cyclic categories | **Polar chart** | [type-polar.md](type-polar.md) |
| Reinforcing cycle; last step feeds first | **Loop** | [type-loop.md](type-loop.md) |
| Hierarchy through containment / scope | **Nested** | [type-nested.md](type-nested.md) |
| Parent → children relationships | **Tree** | [type-tree.md](type-tree.md) |
| Human/agent/team ownership, routing, escalation | **Org chart** | [type-org-chart.md](type-org-chart.md) |
| Stacked abstraction levels | **Layer stack** | [type-layers.md](type-layers.md) |
| Parts of one object pulled apart along one axis | **Exploded axonometric** | [type-exploded.md](type-exploded.md) |
| Floor or site seen from above at an angle | **Axonometric plan** | [type-axonometric-plan.md](type-axonometric-plan.md) |
| Overlap between sets | **Venn** | [type-venn.md](type-venn.md) |
| Ranked hierarchy or conversion drop-off | **Pyramid / funnel** | [type-pyramid.md](type-pyramid.md) |
| Quantitative comparison across categories | **Bar chart** | [type-bar.md](type-bar.md) |
| Start total bridged to end total by signed contributions | **Waterfall** | [type-waterfall.md](type-waterfall.md) |
| Part-of-whole where relative sizes are the story | **Treemap** | [type-treemap.md](type-treemap.md) |
| Cross-tabulated data; fill encodes value per cell | **Heatmap** | [type-heatmap.md](type-heatmap.md) |
| Continuous trends, slopegraph, ridgeline, bump | **Line chart** | [type-line.md](type-line.md) |
| Tasks and phases on a timeline | **Gantt** | [type-gantt.md](type-gantt.md) |
| Correlation/distribution (scatter, bubble, beeswarm, box plot) | **Scatter plot** | [type-scatter.md](type-scatter.md) |
| End-to-end data stack on a container cluster | **High-Level** | [type-high-level.md](type-high-level.md) |
| Multi-actor sequential process with data handoffs | **Process** | [type-process.md](type-process.md) |
| Multi-tier data storage with quality levels | **Medallion** | [type-medallion.md](type-medallion.md) |
| Role-scoped data flow | **Data flow** | [type-data-flow.md](type-data-flow.md) |
| Integration topology: sources → core → consumers | **DP integration** | [type-dp-integration.md](type-dp-integration.md) |
| Per-role / per-component access permissions matrix | **DP security matrix** | [type-dp-security-matrix.md](type-dp-security-matrix.md) |
| Quantity splitting and merging across stages | **Sankey** | [type-sankey.md](type-sankey.md) |
| Causes of one observed effect (root-cause) | **Fishbone** | [type-fishbone.md](type-fishbone.md) |
| Value chain against evolution | **Wardley map** | [type-wardley.md](type-wardley.md) |
| Work-in-progress by state with WIP limits | **Kanban** | [type-kanban.md](type-kanban.md) |
| User stages and feelings | **User journey** | [type-journey.md](type-journey.md) |
| Customer vs service line of visibility | **Service blueprint** | [type-service-blueprint.md](type-service-blueprint.md) |
| Zones, hosts, artifacts, replicas, ports | **Deployment** | [type-deployment.md](type-deployment.md) |
| Fan-in and cycles a tree cannot express | **Dependency graph** | [type-dependency.md](type-dependency.md) |
| Classes with operations, inheritance, composition | **UML class** | [type-uml-class.md](type-uml-class.md) |
| Narrative backbone sliced into releases | **Story map** | [type-story-map.md](type-story-map.md) |
| Physical SQL tables, constraints, indexes, FKs | **Database schema** | [type-db-schema.md](type-db-schema.md) |

## 2. Universal Anti-patterns & Design System

- **Anti-patterns:** Dark mode + cyan/purple glow; JetBrains Mono as blanket dev font; identical boxes; floating legend inside diagram; arrow labels without masking rect; vertical `writing-mode` text on arrows; 3 equal-width summary cards; shadows (use 1px borders); `rounded-2xl` (max 6–10px); >2 coral accents; Mermaid auto-layout clones; any breach of the 6 connector rules.
- **Design System:** [`style-guide.md`](style-guide.md) owns colors/typography (`paper`, `ink`, `muted`, `soft`, `rule`, `accent`, `link`). Instrument Serif (H1/italic callout), Geist sans 600 (node names), Geist Mono (technical sublabels/arrows).

## 3. Mandatory Connector Rules (6)

1. **Orthogonal only:** Rounded elbows `r=8` (`r=6` min); straight `<line>` only when sharing x or y.
2. **Label gap:** 14 chars max, ALL CAPS, opaque mask, 6–10px visible gap from stroke.
3. **No overlaps:** Offset parallel routes by ≥12px; bridge/hop at single crossing.
4. **Fan attach points:** Distinct attach points `L * k / (N + 1)`, ≥12px apart.
5. **No transit behind non-endpoint box:** Reroute (if unavoidable: dashed `4,3`).
6. **Mask before node:** Label mask must not overlap a later node (`python3 <repo-root>/scripts/verify-geometry.py <file>`).

## 4. Pre-Output Checklist (Taste Gate)

- **Type fit:** Semantic pattern chosen if behavioral; matching `type-*.md` loaded; table/paragraph wouldn't do better.
- **Remove test:** No redundant nodes, arrows, or labels.
- **Signal:** ≤2 coral elements; legend covers all types; within complexity budget (≤9 nodes, ≤12 arrows, ≤2 callouts).
- **Technical:** `<svg role="img" aria-labelledby="...">` with prefixed `<title>` & `<desc>` as first child; arrows drawn before boxes; 4px grid; `min-width` = `viewBox` width inside `overflow-x: auto`; run `python3 scripts/self_check.py <file>`.
- **Typography:** Geist sans for names, Geist Mono for technical sublabels, Instrument Serif for title, no JetBrains Mono.
