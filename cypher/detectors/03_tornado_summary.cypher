// Detector 3: Tornado Cash Summary
// One row per case: total deposits, total USD, distinct depositor
// wallets, average deposit size, and laundering duration in minutes.

MATCH (depositor:Wallet)-[tx:SENT]->(tornado:Wallet)
WHERE tx.tornado_interaction = 'deposit'
WITH tx.source_hacker AS source_hacker,
     count(tx) AS total_deposits,
     sum(tx.value_usd) AS total_usd,
     count(DISTINCT depositor.address) AS depositor_wallets,
     min(tx.timestamp) AS first_deposit,
     max(tx.timestamp) AS last_deposit
RETURN source_hacker,
       total_deposits,
       total_usd,
       depositor_wallets,
       total_usd / total_deposits AS avg_deposit_size,
       (toInteger(last_deposit.epochSeconds) -
        toInteger(first_deposit.epochSeconds)) / 60 AS duration_minutes
ORDER BY total_usd DESC;
