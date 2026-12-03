# Photo/background asset notes

- `campus-background.jpg`: locally bundled, AI-generated campus background image for the login and campus hero backgrounds. It is a generic campus scene and is not a photograph of an identified college.
- `library-illustration.svg`: existing vector illustration retained for the library banner. A verified interior library photograph was not bundled because direct image download was unavailable in this workspace.

Images are served through Django static files; no temporary external image URLs are used.
- `login-preview-2026.png`: updated visual preview/reference image with the copyright year shown as 2026. It is not used as the page background because it contains embedded UI text and login controls; the site uses `campus-background.jpg` as the background image.
