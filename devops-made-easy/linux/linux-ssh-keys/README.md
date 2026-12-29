# linux-ssh-keys companion files

Files for the DevOps Made Easy guide `linux-ssh-keys` (Set up SSH keys and fix "Permission denied (publickey)").

- `10-dme.conf`: the sshd drop-in the guide writes to `/etc/ssh/sshd_config.d/10-dme.conf` on the practice server. It turns off password and keyboard-interactive login and blocks root login.
- `ssh-config.example`: the `~/.ssh/config` entry from Step 6.

The guide runs everything in two `ubuntu:26.04` containers on a Docker network named `dme-linux-ssh-net`. No passwords are set or used.

---

Guide: [Set up SSH keys and fix \"Permission denied (publickey)\"](https://www.devopsmadeeasy.dev/guides/linux-ssh-keys.html)
