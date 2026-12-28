<!-- private -->
# Infrastructure plan

Where the websites, backends and AI engines run, and when to move to something bigger. Mobile apps are not deployed here: they are built on a Mac and connect to a server.

**Status:** plan, written 26 December 2026. No server exists yet. Prices are estimates and must be checked before buying.

## Rule

**Spend money only when a step has shown that it is needed.** Every stage uses the same containers and the same deploy steps, so moving up does not mean starting again.

## Stages

| Stage | Machine | Runs | Cost (VND) | Move on when |
|---|---|---|---|---|
| 0. Now | The Mac | Everything, for development | 0 | Device Hub starts in containers on the Mac |
| 1. Trial server | Oracle Always Free (2 OCPU, 12 GB, ARM), or a small paid VPS if none is available | Device Hub and document analysis | 0, or about 170,000 a month | 30 days with automatic deploys, one tested restore, one tested rollback |
| 2. Home server | Used desktop, 16 GB RAM, standard ATX power supply, UPS | Adds Pond Guard, then Solavis | about 7 to 10 million | The pond camera is installed |
| 3. GPU | Same desktop with a used RTX 3060 12 GB | Object detection, pose, optional language model | about 5 to 7 million more | Measured: the CPU cannot keep up |
| 4. New build | Ryzen 7, 16 GB GPU, 32 GB RAM | Everything, with room to grow | about 60 million | Stage 3 is full, and the projects justify it |

Pond Guard never goes to a cloud server: home video would leave the house, and alarms would stop with the internet connection.
No real face data goes to a cloud server either.

## Layout of a server

```mermaid
flowchart LR
  ME[Mac and phone] -->|Tailscale| P[Web proxy]
  P --> A[App backends and websites]
  A --> E[AI engines, private]
  GH[GitHub, tested version] -->|server pulls| D[Deploy script]
  D --> A
  A --> B[Encrypted backup on another machine]
```

| Folder | Content | In Git |
|---|---|---|
| `/srv/cv-playground` | The deployed version. Nobody edits here | yes |
| `/srv/cv-data` | Databases, uploads, models | no, backed up |
| `/etc/cv-playground` | Passwords and settings, readable by root only | no, kept in a password manager |
| `~/dev/cv-playground` | Separate clone for fixes made over SSH (home server only) | yes |

## Automatic deploy

1. A push to `main` runs the tests on GitHub's machines.
2. When they pass, the `production` branch moves to that commit.
3. The server looks every minute. It backs up the data, builds, restarts only what changed and checks `/healthz`.
4. If the check fails, it returns to the previous version and sends a message.

The server only makes outgoing connections. **No GitHub self-hosted runner:** the repository is public, and a pull request could run a stranger's code on the server.
Going back to old code does not undo a database change, which is why the backup comes first.

## Work to do

| # | Task | Stage | Done when |
|---|---|---|---|
| 1 | Container files for Device Hub and document analysis, x86 and ARM | 0 | Both answer `/healthz` on the Mac |
| 2 | Let Device Hub accept a configured host name. Today it answers `localhost` only and has no login | 0 | Opens through the proxy; other names are still refused |
| 3 | Test workflow for the Python projects | 0 | A failing test stops the deploy |
| 4 | Deploy script with health check and rollback | 0 | A deliberately broken version is rolled back |
| 5 | Set up and lock the server | 1 | [Server protection](server-protection.md), "Before going live", is complete |
| 6 | Backup and restore | 1 | Restored on another machine |
| 7 | Pond Guard and its engines on Linux | 2 | Judges a test video the same as on the Mac |
| 8 | Power and network failure test | 2 | Everything returns without a keyboard |
| 9 | Drone detection with `cuda` instead of `coreml` | 3 | Speed and memory measured |

## Limits of the free server

- Oracle halved the free size in 2026 and can change it again. Creating a machine can fail for lack of capacity.
- [Oracle may stop a machine it considers idle](https://docs.oracle.com/en-us/iaas/Content/FreeTier/resourceref.htm). Do not keep the only copy of anything there.
- Stay on the free account type, and create only items marked "Always Free-eligible".
