# Candidate capacity arithmetic

This isolated, non-authorizing implementation computes a componentwise conservative candidate from two authenticated baseline estimates. It retains the stricter configured or 20-GiB reserve, the larger observed legacy and unexplained allowances, a successor allowance and a combined temporary/WAL/drain budget. It does not install or change an active guard, and short observation windows do not guarantee future upper bounds. Synthetic tests exercise reserve precedence, category accounting and invalid inputs.
