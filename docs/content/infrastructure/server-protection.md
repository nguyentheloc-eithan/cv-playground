<!-- private -->
# Server protection

How the server is protected, how trouble is noticed, and what to do in the first minutes. It applies to the cloud trial server and to the home server.

**Status:** plan, written 26 December 2026. Nothing here is set up yet.

**This page is public.** Never write addresses, user names, tokens or passwords here.

## What is protected

| Priority | What | Worst case |
|---|---|---|
| 1 | Pond Guard alarms | Someone falls in and no alarm is sent |
| 2 | Home video, faces | Private life of the family made public |
| 3 | Passwords, tokens, the GitHub account | An attacker takes over everything else |
| 4 | Uploaded device documents | Confidential documents leak |
| 5 | The websites | Out of use for some hours |

## Who or what is likely to cause trouble

| Threat | How likely | Main defence |
|---|---|---|
| Bots trying passwords and known holes | Constant on any public address | No public ports, SSH keys only, updates |
| A bad deploy | High | Tests, health check, rollback |
| Disk failure, or the free machine removed | Medium | Backup on another machine, tested |
| A leaked password or token | Medium | Nothing secret in Git, quick replacement |
| GitHub account taken over: the server runs what is there | Low, severe | Passkey or two-factor login, protected branches |
| A harmful package | Low, severe | Pinned versions, containers without root |
| Theft of the home PC | Low | Encrypted data disk and backups |

## Five lines of defence

### 1. Nothing visible from outside
- The server is reached only through Tailscale. No port is opened on the home router.
- Cloud firewall and server firewall both refuse all incoming traffic, except Tailscale.
- **Docker goes around the `ufw` firewall** ([Docker documentation](https://docs.docker.com/engine/network/packet-filtering-firewalls/)). Publish every port as `127.0.0.1:PORT:PORT`, never `PORT:PORT`.
- AI engines do not check who is calling. They get no published port, or `127.0.0.1` only.
- Tailscale rules let only the owner's devices in. A lost phone is removed from the list at once.
- At home, cameras sit on their own network without internet access. Only the server may reach them.

### 2. Hard to get in
- SSH with keys only; no password login, no root login.
- Two-factor login or a passkey for GitHub, Tailscale, the cloud account and e-mail.
- Security updates install by themselves.
- Pond Guard keeps its token, and Device Hub stays limited to the owner's devices until it has a login.

### 3. Little damage from inside
- Containers run without root, without `privileged`, with limits on memory and processors.
- The Docker socket is never given to a container. Membership of the `docker` group equals root.
- One password per service, in `/etc/cv-playground`, readable by root only.
- `main` and `production` cannot be force-pushed.

### 4. Trouble is noticed
| Watch | Message when |
|---|---|
| Outside check that expects a sign of life every 5 minutes | None for 10 minutes. It must run **outside** the server, or a dead server stays silent |
| `/healthz` of every service | Two failures in a row |
| Pond camera | No picture for 1 minute |
| Disk | Over 80% full |
| Deploy | Every result |
| Backup | Failed, or older than 26 hours |
| SSH login | Every one |

Messages go to Telegram. Send a test message each month: silence must mean "all well".

### 5. Everything can be rebuilt
- Three copies of the data, on two kinds of storage, one outside the house. Encrypted before it leaves the server.
- The server can add backups but not delete old ones, so a break-in cannot destroy them.
- The backup password is in the password manager **and** on paper. Without it the backup is worthless.
- Targets: lose at most 24 hours of data; back in service within 4 hours.

## Before going live

- [ ] SSH from a second window works with the key; only then is password login switched off
- [ ] The way in without SSH is known: cloud console, or monitor and keyboard
- [ ] A scan from outside, such as a phone on mobile data, finds no open port
- [ ] `ss -tlnp` shows only `127.0.0.1`, the Tailscale address, and the local DNS helper
- [ ] Two-factor login is on for all four accounts, and recovery codes are printed
- [ ] The secret scan of the Git history finds nothing
- [ ] A backup was restored on another machine
- [ ] A broken version was rolled back
- [ ] The outside check sent a message when the server was switched off

## Alert levels

| Level | Meaning | Reaction |
|---|---|---|
| Green | All checks pass | Weekly look |
| Yellow | One service down, backup failed, disk filling | Fix today. No new deploys |
| Red | Suspected break-in, leaked secret, Pond Guard blind | Now. Follow the steps below |

## What to do

### Suspected break-in
Signs: an unknown SSH login, an unknown container or process, a processor busy for no reason, a deploy nobody made.

1. **Cut off.** Cloud: block all traffic in the cloud firewall. Home: pull the network cable. Leave it running for now.
2. **People first.** If Pond Guard ran there, tell the family that nobody is watching the pond.
3. **Close the doors, from a clean device.** Sign out all GitHub sessions, remove the server from Tailscale, replace every password and token it knew.
4. **Keep evidence.** Take a disk snapshot, or copy the logs to a USB drive.
5. **Rebuild, never clean.** New system, code from a commit that was checked, data from a backup older than the first sign.
6. **Find the way in** and close it before going back online.
7. If faces or video of other people may have leaked, tell them, and check what the law requires.

### Leaked password or token
1. Replace it at once. Deleting it from Git is not enough: assume it was copied.
2. Look for use in the logs of that service.
3. Then find out how it got out.

### Locked out of SSH
1. Check that Tailscale runs on both sides.
2. Use the cloud console, or monitor and keyboard. Do not open a public SSH port as a shortcut.

### Bad deploy
1. The script goes back by itself. If not, start the previous version by hand.
2. If the database changed, restore the backup made before the deploy.
3. Fix it in the development clone and push. Never edit the deployed copy.

### Pond Guard blind
1. Tell the family, and keep the fence or cover closed.
2. Check power, then network, then camera, then the service.
3. Pond Guard is only a second layer of protection. It never replaces a fence or an adult.

### Disk full
1. Look with `df -h` and `docker system df`.
2. Remove old images and old videos. **Never use `docker system prune --volumes`:** it can delete data.

### Power cut
1. The UPS carries the server, the router and the camera, and shuts the server down cleanly when the battery runs low.
2. When power returns, everything must start by itself. Check that the all-clear message arrives.

## Routine

| When | What | Time |
|---|---|---|
| Weekly | Look at messages, disk, updates that failed | 5 minutes |
| Monthly | Test message, restore one file, restart after updates | 20 minutes |
| Every 3 months | One drill: full restore, broken deploy, or power cut | 1 hour |
| Every 6 months | Remove old devices, keys and accounts | 30 minutes |

After every red alert, write down what happened, when it was noticed and what changes. Keep names and addresses out of this repository.
