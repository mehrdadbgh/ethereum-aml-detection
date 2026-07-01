# Ethereum Money Laundering Detection System

A blockchain forensics pipeline that traces stolen funds across four real DeFi exploits, detects systematic laundering patterns, and produces an interactive risk-scoring dashboard — built with KNIME, Neo4j, and Streamlit.

**$199M traced · 1,243 Tornado Cash deposits detected · 559 wallets analyzed across 3 hops**

---

## Results at a Glance

| Case | Date | Stolen | Tornado Cash Laundered | Pattern | Detection Rate |
|------|------|--------|------------------------|---------|-----------------|
| **Beanstalk Farms** | Apr 2022 | $181M | $75.8M (271 deposits) | Direct deposit, 3-hour window | 100% |
| **Nomad Bridge** | Aug 2022 | $190M | $27.9M* (181 deposits) | 191-wallet convergence → swap → deposit | 100% |
| **Euler Finance** | Mar 2023 | $197M | $1.7M (11 deposits) | Negotiated return + partial laundering | 100% |
| **Harmony Bridge** | Jun 2022 | $100M | $93.6M (780 deposits) | Multi-layer equal split → deposit | 91% |

*Nomad figure reflects Aug-2022 hack-date pricing; actual Aug-2024 deposit value is ≈$39.7M — a known limitation discussed below.*

---

## What This System Detects

- **Tornado Cash laundering signatures** — deposit counts, chunk-size fingerprinting (100/10/1/0.1 ETH), and laundering speed classification
- **Convergence patterns** — many wallets sending statistically identical amounts to one address (Nomad: 191 wallets, std. deviation = 0.0)
- **Splitting patterns** — one wallet distributing to many, including detection of *mechanically equal* splits (`equal_split` flag) that indicate scripted, automated behavior
- **Fund return vs. laundering** — distinguishes funds returned to a protocol from funds genuinely laundered (Euler: 98.6% returned, 0.86% laundered)
- **Cross-case entity linking** — surfaced a North Korea / Lazarus Group connection between the Euler and Ronin Bridge hacks that would be invisible analyzing either case in isolation
- **CEX exposure** — flags funds reaching centralized exchanges with KYC requirements (law-enforcement subpoena opportunities)
- **Composite risk scoring** — a 0–110 point wallet-level score combining all signals above

---

## Architecture

```
┌─────────────┐     ┌──────────────┐     ┌─────────────┐     ┌───────────────┐
│  Etherscan  │ --> │    KNIME     │ --> │    Neo4j    │ --> │   Streamlit   │
│  V2 API     │     │  ETL + Loop  │     │ Graph Store │     │   Dashboard   │
└─────────────┘     └──────────────┘     └─────────────┘     └───────────────┘
```

**Extraction** — A KNIME recursive loop pulls transaction history (native ETH, ERC-20, internal calls) for each wallet via three Etherscan endpoints, expands outward hop-by-hop following the money, and stops when no new funds clear a $10K materiality threshold.

**Graph construction** — Every wallet and transfer is written to Neo4j with proportional historical pricing, Tornado Cash interaction flagging, and known-entity labeling (hackers, exploit contracts, protocol addresses, mixers, exchanges) applied via category-based filtering — not hardcoded address lists in the detection queries themselves — so the frontier-expansion logic and detectors generalize to new cases without code changes.

**Detection** — Six Cypher-based detectors run against the graph: Tornado Cash summary, per-wallet deposits, chunk-pattern fingerprinting, splitting + forwarding speed, convergence (with coefficient-of-variation testing), and composite risk scoring.

**Presentation** — A 5-page Streamlit dashboard (Overview, Tornado Cash, Fund Flow, Risk Scoring, Case Narratives) reads the detector outputs as static JSON, requiring no live database connection to view.

---

## Why These Four Cases

Each case demonstrates a structurally different laundering pattern, chosen deliberately to stress-test different parts of the detection logic:

- **Beanstalk** — the simplest case: one wallet, no intermediaries, straight to Tornado Cash. Validates baseline deposit detection and chunk-pattern fingerprinting.
- **Nomad** — a chaotic multi-actor exploit (300+ independent participants) where the dominant path shows the strongest convergence signal in the dataset, followed by a two-year delay before laundering — testing whether the system can still find the signal under noise and time gaps.
- **Euler** — the only case where *most* of the money came back. Tests whether the system can correctly distinguish a negotiated return from active laundering, rather than flagging every wallet that touched stolen funds as guilty.
- **Harmony** — the deepest case: three layers of splitting before laundering, with four wallets forwarding mechanically identical amounts. Tests multi-hop traversal and the `equal_split` automation-detection logic.

---

## Screenshots

### Dashboard
![Overview](docs/screenshots/dashboard-overview-summary.png)
![Tornado Cash](docs/screenshots/dashboard-tornado-cash.png)
![Fund Flow — Splitting + Speed](docs/screenshots/dashboard-fund-flow.png)
![Risk Scoring](docs/screenshots/dashboard-risk-scoring.png)
![Case Narratives](docs/screenshots/dashboard-case-narratives.png)

### Graph Visualizations (Neo4j Browser)
**Nomad convergence** — 60+ wallets sending statistically identical amounts into one address:
![Nomad Convergence](docs/screenshots/neo4j-nomad-convergence.png)

**Harmony splitting chain** — hacker → splitter → mules → Tornado Cash. Shown two ways: with the mixer node included, so the full laundering chain terminating in Tornado Cash is visible, and without it, so the splitting layers themselves are easier to follow without the mixer's dense cluster of deposit edges dominating the layout:
![Harmony with Mixer](docs/screenshots/neo4j-Harmony-with-mixer.png)
![Harmony without Mixer](docs/screenshots/neo4j-Harmony-without-mixer.png)

**Euler full flow** — exploit contracts → hacker → 5 exploiter wallets → returns / partial laundering / Ronin cross-link:
![Euler Flow](docs/screenshots/neo4j-euler-full-graph.png)

**Beanstalk direct deposit** — a single wallet depositing directly into Tornado Cash with no intermediate layering:
![Beanstalk Direct Deposit](docs/screenshots/neo4j-Beanstalk-full-graph.png)

*(See `docs/screenshots/` for the complete set, including screenshots of every stage of the KNIME workflow itself.)*

---

## Configuring the Pipeline

Double-click the **Initialization** component to open its configuration
dialog and provide:

- **Etherscan API key** (V2)
- **Neo4j connection details** — URI, username, password

### Getting an Etherscan V2 API Key

1. Create a free account at [etherscan.io](https://etherscan.io/register)
2. Go to **My Profile → API Keys**
3. Click **Add**, name the key, and copy it
4. Paste it into the Initialization component's configuration dialog

The free tier (5 calls/second, 100,000 calls/day) is sufficient to run
this pipeline.

## Pipeline Stages

The workflow runs in three stages, in order.

**Initialization** (Component) — sets up database constraints, writes
the seed wallets, and labels known entities.

**ETL** (Meta Node) — extracts on-chain data from Etherscan, transforms
it into the graph's schema, and writes it to Neo4j.

**Detection & Export** (Meta Node) — reads detection results from Neo4j
and exports them as JSON files for the Streamlit dashboard.

Each stage is detailed further below.

![KNIME Workflow Overview](docs/screenshots/knime-workflow-overview.png)

---

## Initialization

Double-click the Initialization component to open its configuration
dialog, where you provide the Etherscan API key and Neo4j connection
details described above. Once configured and executed, Initialization
performs four steps in order:

1. **Connect to Neo4j** using the provided credentials.
2. **Create uniqueness constraints** on `Wallet.address` and
   `SENT.transfer_id` — this runs once, before any data is written, so
   every subsequent `MERGE` in the pipeline is guaranteed to match or
   create exactly one node or relationship. Without this, the same
   wallet or transfer could be written as duplicate nodes across
   different hops.
3. **Write the four seed wallets** (the known hacker addresses for
   Beanstalk, Nomad, Euler, and Harmony) via a Table Creator, flagging
   each as `is_seed = true` and `processed = true`. Marking seeds as
   already processed prevents the frontier-expansion logic later in the
   pipeline from mistakenly trying to re-expand a seed wallet as if it
   were a newly discovered laundering destination.
4. **Label known entities** — a one-time `MERGE` that tags roughly 50
   addresses (exploit contracts, DEX/bridge/mixer infrastructure, CEX
   deposit addresses, and identified intermediary wallets) with a
   `label` and `category` property. This is the foundation that lets
   every later detector and the frontier reader filter by `category`
   (e.g., excluding `DEX`, `Bridge`, `Mixer`) instead of relying on
   hardcoded address lists in the detection logic itself — add one new
   address here and every downstream query benefits automatically. (The
   list of known addresses itself is still entered by hand; see
   [Known Limitations](#known-limitations-phase-2-roadmap).)

![Initialization Config Dialog](docs/screenshots/knime-initialization.png)

---

## ETL

The ETL meta node takes the wallets we want to investigate as input and
feeds them into a recursive loop.

For each iteration, a chunk loop processes the input wallets one at a
time:

Extract: pulls each wallet's transaction history from Etherscan

Transform: converts the raw API response into the schema the graph
needs (pricing, Tornado Cash flagging, transfer IDs, etc.)

Load: writes the transformed transactions into Neo4j

Once the chunk loop finishes processing all wallets for the current hop,
the Frontier Reader looks at the most recent hop's transactions and
finds wallets that received more than $10,000 in total, are not already
known infrastructure (DEX, Bridge, Mixer, Protocol, CEX), are not the
Ronin Bridge Exploiter (a known cross-case actor permanently excluded
from expansion), and have not already been processed.

If the Frontier Reader returns at least one wallet, those wallets become
the input for the next iteration of the recursive loop. If it returns
nothing, the loop ends — there is no more money to trace.

![ETL Meta Node](docs/screenshots/knime-etl-extract-transform-load.png)

### Extraction

For the wallet currently being processed, this meta node constructs the
request URLs for three Etherscan endpoints — native ETH transactions,
internal transactions, and ERC-20 token transactions — using the wallet
address and API key. All three requests are sent in parallel, with a
one-second delay afterward to stay within Etherscan's rate limit.

After the data is extracted and parsed from JSON, the row count is
checked. If any endpoint returns exactly 1,000 rows (Etherscan's
per-request cap), a pagination meta node continues fetching from that
wallet's last block number onward, up to a maximum of 10,000 rows. The
pagination logic itself is detailed inside that meta node.

![Extraction Meta Node](docs/screenshots/knime-extract.png)

#### Pagination

First, the row count from the previous request is checked. If it's
exactly 1,000, a recursive loop finds the last block number among those
1,000 rows, adds 1 to it, and builds a new request starting from that
block number. This repeats — each time fetching another page and
checking the count — until either a response comes back with fewer than
1,000 rows (meaning the wallet's full history has been retrieved) or a
cap of 10,000 rows is reached. This means high-activity wallets are
fully captured rather than silently truncated at Etherscan's per-request
limit.

### Transform

First, transactions are checked for completeness (no errors) and a
value greater than 0. A `transfer_type` column is added so that
transactions from each of the three endpoints remain distinguishable
after they're combined.

The token contract addresses and USD prices for every asset involved in
these four cases were entered manually via a Table Creator — both to
filter out airdrops and spam tokens, and to apply historical pricing.
This is a deliberate MVP simplification rather than a missing feature;
see [Known Limitations](#known-limitations-phase-2-roadmap) for how this
would be automated.

Finally, a unique transfer ID is built from the transaction hash, sender
address, receiver address, and contract address, and the data from all
three endpoints is merged into one unified structure.

![Transform Meta Node](docs/screenshots/knime-transform.png)

### Load

This meta node writes the transformed batch to Neo4j using two writer
nodes.

**Write Wallets & Transactions** merges each transaction's sender and
receiver as `Wallet` nodes (creating them on first sight, updating
`last_seen` on subsequent sightings) and merges the transaction itself
as a `SENT` relationship between them, keyed on the unique transfer ID
built during Transform. The current recursive loop iteration is passed
in via flow variable and stored as `hop_index` on both the sender wallet
and the transaction, so every piece of data can be traced back to
exactly which hop of the investigation discovered it.

**Mark Wallets as Processed** then flags every wallet that was just
written as `processed = true`, immediately after its transactions are
written. This is what the Frontier Reader checks in the next loop
iteration to avoid re-investigating a wallet that's already been
expanded.

![Load Meta Node](docs/screenshots/knime-load.png)

---

## Detection & Export

This meta node contains eight sub-meta-nodes, one per detector. Each
follows the same pattern: read from Neo4j, parse the JSON response,
enrich it with case names and any derived columns, clean the table,
convert it to JSON, and write it out via a JSON Writer node. Every file
is saved to `aml-dashboard/data`, a path relative to the current
workflow's own data directory — so the export location moves with the
workflow rather than being hardcoded to one machine.

The eight detectors are:

**1. Tornado Cash by Wallet** — every wallet that deposited into Tornado
Cash, with deposit count, total USD, the hop at which it was first seen,
and the first/last deposit timestamps. This is the wallet-level view of
laundering activity.

**2. Chunk Pattern** — the size and frequency of each Tornado Cash
deposit amount per case. Tornado Cash only accepts fixed denominations
(0.1, 1, 10, 100 ETH), so this reveals the exact batching fingerprint
each hacker used.

**3. Tornado Cash Summary** — one row per case, aggregating detector 1
up to the case level: total deposits, total USD, number of distinct
depositor wallets, average deposit size, and how many minutes elapsed
between the first and last deposit.

**4. Convergence** — finds wallets that received funds from more than 5
distinct senders, grouped by token, and flags whether those senders sent
*statistically identical* amounts (standard deviation under 1% of the
average). A true flag here is a strong signal of automated, scripted
fund collection rather than organic activity.

**5. Splitting + Speed** — the inverse of convergence: wallets that sent
funds to more than 2 distinct receivers, with the same equal-amount test
applied to outgoing transfers (`equal_split`). Also calculates how many
minutes passed between a wallet first receiving funds and first
forwarding them (`minutes_to_forward`), which captures how quickly a
wallet acted once funds arrived.

**6. Risk Scoring** — a composite 0–110 point score per wallet, built
from five weighted components: Tornado Cash deposit count, Tornado Cash
USD value, splitting behavior, convergence behavior, and total value
received. Each component is scored on its own tiered scale and summed,
producing a single ranked list of the highest-risk wallets across all
cases.

**7. Graph Data** — the edge list used to render the fund-flow graph in
the Streamlit dashboard: every transfer above $1,000 that isn't routine
DEX/Bridge/Mixer activity, with source and target labels attached.

**8. CEX Alerts** — any wallet that sent funds directly to a known
centralized exchange deposit address. Funds reaching a CEX are
significant because exchanges enforce KYC, making this a concrete
law-enforcement follow-up opportunity.

![Detection and Export Meta Node](docs/screenshots/knime-detection-export.png)

---

## Running It Yourself

### Dashboard only (no database required)

This runs just the Streamlit dashboard using the pre-exported JSON data
already included in the repo — no Neo4j, no KNIME, no API key needed.

```bash
cd dashboard
python -m venv venv
venv\Scripts\activate        # on Mac/Linux: source venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Step by step, this:

1. Moves into the `dashboard` folder, where `app.py` and
   `requirements.txt` live
2. Creates an isolated Python environment (`venv`) so the packages
   below don't get mixed in with anything else on your machine
3. Activates that environment
4. Installs the three required packages (Streamlit, Plotly, Pandas)
   into it
5. Launches the dashboard

Once running, it opens automatically in your browser at
`http://localhost:8501`. To stop it, go back to the terminal and press
`Ctrl+C`.

### Full graph (restore the real extracted data)

The complete extracted graph (559 wallets, 2,345+ transactions, all
labels) is included as a Neo4j dump file at
`backup/ethereum-aml-graph-2026-06-28T07-20-18.dump`.

The `neo4j-admin` command line tool isn't on your system PATH by default
in most Neo4j Desktop installs, so the simplest way to restore it is
through the Neo4j Desktop GUI:

1. Create a new, empty DBMS instance in Neo4j Desktop
2. Choose the option to create an instance **from a dump file**
   (wording varies slightly by Neo4j Desktop version)
3. Select the `.dump` file above
4. Start the instance once loading finishes

Then explore the Cypher queries in `cypher/detectors/` directly against the restored graph in Neo4j Browser.

### Full pipeline (re-run extraction from scratch)
Open `knime/ethereum_pipeline.knwf` in KNIME Analytics Platform. Double-click the Initialization component to open its configuration dialog and enter your Etherscan API key and Neo4j credentials, then execute. Requires a running Neo4j instance.

---

## Known Limitations (Phase 2 Roadmap)

This is an MVP. The following limitations are known and intentionally documented rather than hidden:

1. **Hack-date pricing** — USD values use a fixed price-per-case rather than transaction-date pricing. This is accurate for cases where laundering happened within days of the hack (Beanstalk, Euler, Harmony) but understates Nomad's actual 2024 laundering value by ~30%. Transaction-date pricing via a monthly price table is the planned fix.
2. **DEX swap edges appear bidirectional** — token swaps through a DEX show as two separate transfers (in and out) rather than one collapsed swap edge, inflating raw transaction counts. Reporting is directional and never sums both legs, but a proper swap-collapsing transform is future work.
3. **Harmony detection sits at 91%** (780/857 documented deposits) — the gap is one wallet that fell below the $10K frontier threshold plus a SushiSwap pool false-positive in the extraction path.
4. **Post-Tornado privacy tools** (Railgun, etc.) are not traced — roughly half of Harmony's laundered funds reportedly moved to Railgun after Tornado Cash was sanctioned, outside this system's current scope.
5. **Manual token/pricing tables** — token contract addresses and USD prices for the assets involved in these four cases were entered by hand via a KNIME Table Creator, both to filter out spam/airdrop tokens and to apply historical pricing. This was a deliberate MVP-scope decision, not a missing capability: a production version would resolve token metadata dynamically (e.g., via a token registry API) and pull historical prices from a market data API keyed by transaction date, removing the need to hardcode anything when adding a new case.
6. **Manually curated known-entity list** — the ~50 addresses labeled during Initialization (exploit contracts, DEX/bridge/mixer infrastructure, CEX deposits, identified intermediary wallets) were researched and entered by hand. This is what currently lets every detector and the frontier reader filter by `category` instead of hardcoded address lists in the *detection* logic — but the underlying *label source* is still manual. A production version would maintain this as an external, continuously updated entity-tagging dataset (similar to commercial blockchain attribution services) rather than a static in-workflow list, so new infrastructure and known actors are picked up automatically rather than requiring a workflow edit.

---

## Tech Stack

- **KNIME Analytics Platform** — ETL orchestration, recursive extraction loop, Etherscan API integration
- **Neo4j** — graph database for fund-flow storage and Cypher-based pattern detection
- **Etherscan V2 API** — on-chain transaction data (native ETH, ERC-20, internal calls)
- **Python / Streamlit** — interactive dashboard, served as static JSON with no live dependencies
- **Plotly** — dashboard charting and the in-browser fund-flow graph visualization

---

## Author

Built as a portfolio project targeting blockchain analytics / AML engineering roles. Feedback welcome.
