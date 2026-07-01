// Detector 8: CEX Alerts
// Any wallet that sent funds directly to a known centralized exchange
// deposit address. CEX exposure is a concrete law-enforcement
// follow-up opportunity, since exchanges enforce KYC.

MATCH (from:Wallet)-[tx:SENT]->(cex:Wallet)
WHERE cex.category = 'CEX'
AND tx.source_hacker IS NOT NULL
RETURN from.address AS sender_wallet,
       coalesce(from.label, '') AS sender_label,
       cex.address AS cex_address,
       cex.label AS cex_label,
       tx.source_hacker AS source_hacker,
       sum(tx.value_usd) AS total_sent_to_cex,
       count(tx) AS tx_count
ORDER BY total_sent_to_cex DESC;
