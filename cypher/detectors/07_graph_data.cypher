// Detector 7: Graph Data
// Edge list used to render the fund-flow graph in the Streamlit
// dashboard: transfers above $1,000 excluding routine DEX/Bridge/Mixer
// infrastructure, with source/target labels attached.

MATCH (from:Wallet)-[tx:SENT]->(to:Wallet)
WHERE tx.value_usd > 1000
AND tx.tornado_interaction = 'none'
AND tx.source_hacker IS NOT NULL
AND (from.category IS NULL OR NOT (from.category IN ['DEX','Bridge','Mixer']))
AND (to.category IS NULL OR NOT (to.category IN ['DEX','Bridge','Mixer']))
WITH from, to,
     tx.source_hacker AS source_hacker,
     max(tx.hop_index) AS hop_index,
     sum(tx.value_usd) AS value,
     collect(DISTINCT tx.token_symbol)[0] AS token_symbol
RETURN from.address AS source,
       coalesce(from.label, '') AS source_label,
       to.address AS target,
       coalesce(to.label, '') AS target_label,
       value,
       source_hacker,
       hop_index,
       token_symbol
ORDER BY value DESC
LIMIT 150;
