// Detector 2: Chunk Pattern
// Size and frequency of each Tornado Cash deposit amount per case.
// Tornado Cash only accepts fixed denominations (0.1/1/10/100 ETH),
// so this reveals each hacker's exact batching fingerprint.

MATCH (depositor:Wallet)-[tx:SENT]->(tornado:Wallet)
WHERE tx.tornado_interaction = 'deposit'
RETURN depositor.source_hacker AS source_hacker,
       tx.value_usd AS chunk_size,
       count(tx) AS frequency
ORDER BY source_hacker, frequency DESC;
