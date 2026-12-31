# Installing Beyond Boundaries

This package is for your GitHub **profile repository**, NOT your Vercel portfolio repository.

1. Sign in to GitHub. A profile README lives in the public repository named exactly as your username: `PuvaneswaranShangethana/PuvaneswaranShangethana`.
2. If the repository already exists, clone it to a new folder and keep the original README in Git history. Otherwise, create a public repository called `PuvaneswaranShangethana` (initializing a README is fine), then clone it.
3. Copy the package contents into the repository root. Make sure `README.md` and the `assets` folder are side by side. Do not put them inside a nested folder. Include `.github` and `scripts` only if you want automatic activity updates.
4. Commit and push the new README and asset files. Visit your public GitHub profile to view it.

## Optional activity dashboard

The included workflow refreshes the cards once daily (04:20 UTC, approximately 09:50 Sri Lanka time) and on manual request. It uses the built-in GitHub Actions token and writes only `assets/activity.svg`, `assets/graphs.svg` and `assets/github-trophies.svg`. It does not require a personal access token, publish LinkedIn posts, or edit your portfolio.

After publishing, open your profile repository > Actions > Refresh profile activity > Run workflow. The initial graphs show pending states instead of invented statistics. Career trophies reflect documented personal milestones; GitHub milestone trophies are custom, not official GitHub awards.

If the workflow cannot push, review Actions repository permissions and any branch protection. Only give the workflow contents write permission on this profile repository if you want it to make these automated commits. Do not change broad organization security settings. You may omit the workflow entirely and the rest of the profile will work.

## Assets

The original project cards and cover are local SVG images, so no API is needed to display the design. External shields.io badges may depend on that service; the links remain available in the footer. Tech icons reused from the portfolio's Devicon collection include its license. The four project links originate from your existing portfolio project data.

## Maintenance

Edit the README or its local SVG assets to update your profile and project cards. The activity workflow updates the graphs and GitHub milestone cards, not career trophies or project entries.
