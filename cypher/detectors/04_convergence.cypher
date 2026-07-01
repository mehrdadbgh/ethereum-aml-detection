// Detector 4: Convergence
// Wallets receiving from more than 5 distinct senders, grouped by
// token. Flags whether senders sent statistically identical amounts
// (std dev under 1% of average) — a signature of automated collection.

MATCH (sender:Wallet)-[tx:SENT]->(receiver:Wallet)
WHERE tx.tornado_interaction = 'none'
AND tx.value_usd > 1000
WITH receiver,
     tx.source_hacker AS source_hacker,
     tx.token_symbol AS token_symbol,
     count(DISTINCT sender) AS sender_count,
     sum(tx.value_usd) AS total_received,
     stDev(tx.value_usd) AS amount_std_dev,
     avg(tx.value_usd) AS amount_avg
WHERE sender_count > 5
RETURN receiver.address AS wallet,
       coalesce(receiver.label, '') AS wallet_label,
       source_hacker,
       token_symbol,
       sender_count,
       total_received,
       amount_avg,
       amount_std_dev,
       CASE WHEN amount_std_dev / amount_avg < 0.01
            THEN true ELSE false END AS equal_amounts
ORDER BY sender_count DESC;
