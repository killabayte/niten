# Operations

- Staging and production run the same files. A push to `main` updates both within a minute, `settings.ini` included.
- The code needs no package so far. The hosts install the packages of `requirements.txt`, if there is one, with each push, and somebody in the team has to follow the security notices of each.
- `mode = direct` sends a message at once, which the people on call depend on. `mode = batch` collects messages for up to ten minutes.
