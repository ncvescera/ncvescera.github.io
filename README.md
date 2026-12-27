# Academic website

A personal research site for GitHub Pages. GitHub Actions builds it, fills the
Papers page from Google Scholar and the Projects page from GitHub, and puts it online.

## Set it up

1. Put these files in the repository of your site. For `https://USERNAME.github.io`
   that is the repository called `USERNAME.github.io`.

   ```sh
   git clone https://github.com/USERNAME/USERNAME.github.io
   cd USERNAME.github.io
   git rm -r .                        # removes an old site; its history is kept
   # copy everything from this folder here, including the hidden .github folder
   git add -A
   git commit -m "New website"
   ```

2. Fill in `_config.yml`: at least `title`, `github_username` and `google_scholar`.
   Your Google Scholar profile must be public.
3. List your repositories in `_data/projects.yml`.
4. On GitHub, open **Settings > Pages** and set **Source** to **GitHub Actions**.
5. Commit and run `git push`. Follow the progress in the **Actions** tab.

## Change something

You can edit every file on github.com with the pencil button. Each commit to the
main branch updates the site after a minute or two.

| What | Where |
| --- | --- |
| Name, role, links, photo | `_config.yml` |
| Home page text | `index.md` |
| News on the Home page | `_data/news.yml` |
| Repositories on the Projects page | `_data/projects.yml` |
| PDF, DOI or code links of a paper, or hiding a wrong entry | `_data/papers.yml` (optional) |
| CV text | `cv.md` |
| CV as a PDF | upload it as `assets/cv.pdf`; the download link appears by itself |
| Colours | the top of `assets/css/style.css` |

To add a page, create a file such as `teaching.md`. It joins the menu because it has a `nav_order`:

```markdown
---
title: Teaching
nav_order: 5
---

Text in Markdown.
```

## How the papers update

Every Monday, and when you press **Run workflow** in the Actions tab, the site reads your
public Google Scholar profile and saves the result in `_data/generated/publications.json`.
This adds a commit to the repository, so run `git pull` before you edit on your computer.

An ordinary push reuses the saved list if it is less than 6 days old. Stars, descriptions
and dates of your repositories are refreshed on every run.

Each paper links to its Google Scholar entry. At most the 100 most recent papers are listed.

### If the papers stop updating

Google Scholar has no official API and sometimes refuses requests from servers, including
GitHub's. The site then stays online with the last saved papers, and GitHub emails you
that the `papers-check` job failed. An occasional failure fixes itself the next Monday.
If it keeps failing, use one of these:

- **SerpApi, automatic.** Create a free account at [serpapi.com](https://serpapi.com) and copy
  your API key. In the repository, open **Settings > Secrets and variables > Actions**,
  create a secret named `SERPAPI_KEY` and paste the key. It is used only when Google
  Scholar refuses.
- **Your computer, by hand.** Run the two commands below, then commit and push.

  ```sh
  pip install -r scripts/requirements.txt
  python scripts/fetch_publications.py
  ```

GitHub switches off the weekly run of a public repository after 60 days without activity.
If that happens, open the Actions tab and enable the workflow again.

## Preview on your computer (optional)

This needs Python and Ruby 3.3 or later.

```sh
pip install -r scripts/requirements.txt
python scripts/fetch_repositories.py
bundle install
bundle exec jekyll serve
```

Then open http://localhost:4000.
