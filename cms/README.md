# Pages CMS

The public site is a static GitHub Pages artifact. The hosted Pages CMS Free project uses `.pages.yml`. Install its GitHub App on this repository only and use **Collaborators → Invite collaborator**. Invite trusted editors by their email addresses. Keep the project on the Free plan.

- **Articole** creates articles using a visual editor. Turn on **Publică pe site** to include a page in Articole, Anunțuri and the sitemap. Existing historical articles stay in the legacy HTML archive.
- **Subiecte și bareme** uploads a PDF and adds it to the year and class for Sector, Municipală, Republicană or Baraj. Existing archive files remain available.
- **Rezultate internaționale** edits the existing IPhO, EuPhO, BPO and IJSO editions and adds new ones.

The repository is public. An article with publication switched off is excluded from the website but its source is still visible in GitHub. Upload only material intended for public release.

The GitHub Pages source should be **GitHub Actions**. The **Publish static site** workflow builds and deploys each saved change. If a build fails, review the workflow log and correct or revert the last content commit. The published site keeps serving the last successful build.

To build locally, install the packages in `cms/requirements.txt` and run `python cms/build.py _site`. Use a new output directory. The output contains only the public static website and media.
