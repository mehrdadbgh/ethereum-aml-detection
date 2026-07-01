// Detector 1: Tornado Cash by Wallet
// Every wallet that deposited into Tornado Cash, with deposit count,
// total USD, first hop seen, and first/last deposit timestamps.

MATCH (depositor:Wallet)-[tx:SENT]->(tornado:Wallet)
WHERE tx.tornado_interaction = 'deposit'
RETURN depositor.address AS wallet,
       coalesce(depositor.label, '') AS wallet_label,
       depositor.source_hacker AS source_hacker,
       count(tx) AS deposit_count,
       sum(tx.value_usd) AS total_deposited_usd,
       min(tx.hop_index) AS hop_index,
       min(tx.timestamp) AS first_deposit,
       max(tx.timestamp) AS last_deposit
ORDER BY total_deposited_usd DESC;
