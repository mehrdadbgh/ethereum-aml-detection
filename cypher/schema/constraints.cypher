// Run once, at the start of the pipeline (Initialization).
// Ensures every wallet address is unique, and every transfer_id
// is unique, so all later MERGE operations match-or-create exactly
// one node/relationship instead of risking duplicates.

CREATE CONSTRAINT wallet_address IF NOT EXISTS
FOR (w:Wallet) REQUIRE w.address IS UNIQUE;

CREATE CONSTRAINT transfer_id IF NOT EXISTS
FOR ()-[t:SENT]-() REQUIRE t.transfer_id IS UNIQUE;

// Note: in KNIME, these run as two separate Neo4j Execute nodes.
// A single Neo4j node can only run one Cypher statement at a time.
