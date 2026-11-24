-- Removes the templated "expanded-2026-08" block from published research posts.
--
-- Why: the block (headings like "Putting 3 5 Million Crypto Backtests into practice",
-- plus a checklist and question list) is identical across posts and was generated
-- from the slug. The source files in marketing/blog-posts/ were cleaned on
-- 2026-11-04 (backup: marketing/blog-posts.backup-2026-11-04.tar.gz), but the
-- backend seed uses ON CONFLICT DO NOTHING, so rows already in production keep
-- the old content until this runs.
--
-- It cuts each post at the marker instead of overwriting it with the file, so the
-- brand name already in the row ("Agon Trade" on the agon build) is preserved.
-- Run the preview first, inside a transaction, and check the counts.

BEGIN;

-- 1. Preview: which rows would change, and how much text each loses.
SELECT slug,
       published,
       length(content) AS before_chars,
       strpos(content, '<!-- expanded-2026-08 -->') - 1 AS after_chars
FROM blog_posts
WHERE strpos(content, '<!-- expanded-2026-08 -->') > 0
  AND slug <> 'convexity-crypto-options'
ORDER BY slug;

-- 2. Cut at the marker.
UPDATE blog_posts
SET content = rtrim(left(content, strpos(content, '<!-- expanded-2026-08 -->') - 1)),
    updated_at = NOW()
WHERE strpos(content, '<!-- expanded-2026-08 -->') > 0
  AND slug <> 'convexity-crypto-options';

-- 3. Keep a disclaimer on posts whose own body had none (the block carried it).
UPDATE blog_posts
SET content = content || E'\n<p><em>Research, not investment advice.</em></p>'
WHERE slug IN (
    'api-key-security-trading-bots', 'circuit-breakers-trading-bots',
    'custody-risk-crypto-trading', 'strategy-version-control',
    'trading-bot-access-controls', 'trading-bot-audit-logs',
    'trading-bot-incident-response', 'trading-bot-monitoring',
    'trading-strategy-deployment-lifecycle'
)
AND content NOT ILIKE '%not investment advice%';

-- 4. Check nothing templated is left, then COMMIT (or ROLLBACK).
SELECT slug FROM blog_posts WHERE content LIKE '%into practice</h2>%';

-- COMMIT;
