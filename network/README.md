# Join endpoint

`POST /join` stores a waitlist signup from `site/join.html`: email, role (person, builder or both), country, and,
only if the visitor ticks the consent box, their answers to the page's five questions. One row per email.

Deploy on Railway: a service from this folder plus a Postgres plugin. Set `DATABASE_URL` (from the plugin) and
`ALLOWED_ORIGINS` to the site's origin (for example `https://nikshepsvn.github.io,https://lgm.network`). Then put
the service URL in `site/join.html` (`<meta name="lgm:join-endpoint">`) and rebuild the site.

Export signups: `psql "$DATABASE_URL" -c "\copy joins to 'joins.csv' csv header"`.
