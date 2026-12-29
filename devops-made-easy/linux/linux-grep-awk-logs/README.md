# Sample logs for "Search and count log lines with grep, awk, sed and uniq"

Companion files for the DevOps Made Easy guide `linux-grep-awk-logs`.

- `access.log`: 20 lines in nginx's default "combined" log format.
- `app.log`: 10 lines from a made-up orders API.

Both files are invented for practice. The IP addresses come from the documentation ranges in RFC 5737
(192.0.2.0/24, 198.51.100.0/24 and 203.0.113.0/24), and the e-mail addresses use example.com.
They contain no real data, passwords or tokens.

The guide creates the same two files with `cat > FILE <<'EOF'`, so you don't need to download them.
If you do, copy them into a practice folder before you try the `sed -i` steps, which change files in place.

---

Guide: [Search and count log lines with grep, awk, sed and uniq](https://www.devopsmadeeasy.dev/guides/linux-grep-awk-logs.html)
