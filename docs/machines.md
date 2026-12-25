<!-- Last updated: 2026-10-21 (new, D21: Bench row, history row, ship v2.189.3) -->
# Machines — ecothrift-dashboard

Where this repo lives and where it has been built. Every other file uses repo-relative paths; anything that differs by machine is looked up here. Shape: `{master}/templates/machines-template.md` v1 · standard: `{master}/standards/machines.md` (D21).

## Current build machine

**Bench** since 2026-10-21 (the first date on record; every release before it was built on Bench too). It ships and deploys.

## Machines

| House name | Computer name | Board UUID | Remote Control name | Coding root | This repo | Master folder | Status | First used | Last used |
|---|---|---|---|---|---|---|---|---|---|
| Bench | CANFIELD-MAIN | 4C4C4544-0030-3510-804A-CAC04F334C33 | unverified | `C:\Coding` | `C:\Coding\ecothrift-dashboard` | `C:\Coding\.ai` | current | 2026-02-13 | 2026-10-21 |

Computer name: `$env:COMPUTERNAME`. Board UUID: `(Get-CimInstance Win32_ComputerSystemProduct).UUID`.

Worktrees sit under the coding root in `_worktrees\ecothrift-dashboard--<slug>` (house rule D7), or in `.claude\worktrees\` inside this repo when the Claude app makes them.

## Machine paths

Only the absolute paths a tool or folder can't get from PATH or an env var. Scripts look in this order: PATH, then the env var, then this table.

| Machine | What | Env var | Path | Why it's here |
|---|---|---|---|---|
| Bench | PostgreSQL 18 client (`psql`, `pg_dump`, `pg_restore`) | `PSQL` | `C:\Program Files\PostgreSQL\18\bin\psql.exe` | On the user PATH, but read-only prod queries call it by full path; `scripts/db/` needs its `bin` folder on PATH |
| Bench | Microsoft Edge, headless (poster and print renders, `.ai/extended/creative-method.md`) | `EDGE` | `C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe` | Not on PATH |

## Ship and deploy log

Newest first. One row per ship (`ship.md`) and per deploy (`deploy.md`). A deploy row goes out with the next ship.

| Date | Event | Version | Commit | Heroku release | Machine | Session |
|---|---|---|---|---|---|---|
| 2026-12-25 | ship | v2.384.1 | (this version's commit) | — | Bench | └ Evolve - Buying |
| 2026-12-25 | deploy | v2.384.0 | 2a204686 | v789 | Bench | Eco-Thrift - Mainline |
| 2026-12-25 | ship | v2.384.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-25 | deploy | v2.383.0 | 4fd8b8b8 | v788 | Bench | Eco-Thrift - Mainline |
| 2026-12-25 | ship | v2.383.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-22 | deploy | v2.382.0 | f992b958 | v787 | Bench | Eco-Thrift - Mainline |
| 2026-12-22 | ship | v2.382.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-21 | deploy | v2.381.0 | 43625341 | v786 | Bench | Eco-Thrift - Mainline |
| 2026-12-21 | ship | v2.381.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-21 | deploy | v2.380.2 | 9f7f2c8b | v785 | Bench | Eco-Thrift - Mainline |
| 2026-12-21 | ship | v2.380.2 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-18 | deploy | v2.380.1 | 5ad4a2ac | v784 | Bench | Eco-Thrift - Mainline |
| 2026-12-18 | ship | v2.380.1 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-18 | deploy | v2.380.0 | 9a4233a1 | v783 | Bench | Eco-Thrift - Mainline |
| 2026-12-18 | ship | v2.380.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-18 | deploy | v2.379.2 | 8d6e845a | v782 | Bench | Eco-Thrift - Mainline |
| 2026-12-18 | ship | v2.379.2 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-18 | deploy | v2.379.1 | 5f343d48 | v781 | Bench | Eco-Thrift - Mainline |
| 2026-12-18 | ship | v2.379.1 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-18 | deploy | v2.379.0 | aa078d1e | v780 | Bench | Eco-Thrift - Mainline |
| 2026-12-18 | ship | v2.379.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-18 | deploy | v2.378.1 | e1dace8d | v779 | Bench | Eco-Thrift - Mainline |
| 2026-12-18 | ship | v2.378.1 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-18 | deploy | v2.378.0 | dd84520c | v778 | Bench | Eco-Thrift - Mainline |
| 2026-12-18 | ship | v2.378.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-17 | deploy | v2.377.1 | 21b38630 | v777 | Bench | Eco-Thrift - Mainline |
| 2026-12-17 | ship | v2.377.1 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-17 | deploy | v2.377.0 | 41db4bde | v776 | Bench | Eco-Thrift - Mainline |
| 2026-12-17 | ship | v2.377.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-17 | deploy | v2.376.0 | a260c4f8 | v775 | Bench | Eco-Thrift - Mainline |
| 2026-12-17 | ship | v2.376.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-14 | deploy | v2.375.2 | 81bbb5c0 | v774 | Bench | Eco-Thrift - Mainline |
| 2026-12-14 | ship | v2.375.2 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-14 | deploy | v2.375.1 | 7c1031b8 | v773 | Bench | Eco-Thrift - Mainline |
| 2026-12-14 | ship | v2.375.1 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-14 | deploy | v2.375.0 | 24ec4b6a | v772 | Bench | Eco-Thrift - Mainline |
| 2026-12-14 | ship | v2.375.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-14 | deploy | v2.374.2 | d61df2ed | v771 | Bench | Eco-Thrift - Mainline |
| 2026-12-14 | ship | v2.374.2 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-14 | deploy | v2.374.1 | d83fda0e | v770 | Bench | Eco-Thrift - Mainline |
| 2026-12-14 | ship | v2.374.1 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-14 | deploy | v2.374.0 | 42d3ff26 | v769 | Bench | Eco-Thrift - Mainline |
| 2026-12-14 | ship | v2.374.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-11 | deploy | v2.373.1 | 82519b1c | v766 | Bench | Eco-Thrift - Mainline |
| 2026-12-11 | ship | v2.373.1 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-11 | deploy | v2.373.0 | f8fea813 | v765 | Bench | Eco-Thrift - Mainline |
| 2026-12-11 | ship | v2.373.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-11 | ship | v2.372.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-10 | deploy | v2.371.2 | 912d5670 | v764 | Bench | Eco-Thrift - Mainline |
| 2026-12-10 | ship | v2.371.2 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-10 | ship | v2.371.1 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-10 | deploy | v2.371.0 | 3cf61bbb | v763 | Bench | Eco-Thrift - Mainline |
| 2026-12-10 | ship | v2.371.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-10 | deploy | v2.370.3 | d066739c | v762 | Bench | Eco-Thrift - Mainline |
| 2026-12-10 | ship | v2.370.3 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-10 | deploy | v2.370.2 | 2baebfc4 | v761 | Bench | Eco-Thrift - Mainline |
| 2026-12-10 | ship | v2.370.2 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-10 | deploy | v2.370.1 | 68f3d8a5 | v760 | Bench | Eco-Thrift - Mainline |
| 2026-12-10 | ship | v2.370.1 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-10 | deploy | v2.370.0 | a316c894 | v759 | Bench | └ #281 Fix Receiving on phones |
| 2026-12-10 | ship | v2.370.0 | (this version's commit) | — | Bench | └ #281 Fix Receiving on phones |
| 2026-12-10 | deploy | v2.369.0 | 8a3f5393 | v758 | Bench | Eco-Thrift - Mainline |
| 2026-12-10 | ship | v2.369.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-10 | deploy | v2.368.1 | c464ab07 | v757 | Bench | Eco-Thrift - Mainline |
| 2026-12-10 | ship | v2.368.1 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-10 | deploy | v2.368.0 | dfe82510 | v756 | Bench | Eco-Thrift - Mainline |
| 2026-12-10 | ship | v2.368.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-09 | deploy | v2.367.1 | 31762667 | v755 | Bench | Eco-Thrift - Mainline |
| 2026-12-09 | ship | v2.367.1 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-09 | deploy | v2.367.0 | b5f3733a | v754 | Bench | Eco-Thrift - Mainline |
| 2026-12-09 | ship | v2.367.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-09 | deploy | v2.366.1 | 58e7e1dc | v753 | Bench | Eco-Thrift - Mainline |
| 2026-12-09 | ship | v2.366.1 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-09 | ship | v2.366.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-09 | ship | v2.365.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-09 | ship | v2.364.1 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-09 | ship | v2.364.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-09 | ship | v2.363.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-09 | deploy | v2.362.1 | 71f56c79 | v752 | Bench | Eco-Thrift - Mainline |
| 2026-12-09 | ship | v2.362.1 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-08 | deploy | v2.362.0 | ec49e8ac | v751 | Bench | Eco-Thrift - Mainline |
| 2026-12-08 | ship | v2.362.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-08 | deploy | v2.361.1 | 4fc169bc | v750 | Bench | Eco-Thrift - Mainline |
| 2026-12-08 | ship | v2.361.1 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-08 | deploy | v2.361.0 | fb1725c0 | v749 | Bench | Eco-Thrift - Mainline |
| 2026-12-08 | ship | v2.361.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-08 | ship | v2.360.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-08 | deploy | v2.359.0 | e475aaae | v748 | Bench | Eco-Thrift - Mainline |
| 2026-12-08 | ship | v2.359.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-08 | deploy | v2.358.0 | fb0d2eaa | v747 | Bench | Eco-Thrift - Mainline |
| 2026-12-08 | ship | v2.358.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-08 | deploy | v2.357.0 | c6b3092f | v746 | Bench | Eco-Thrift - Mainline |
| 2026-12-08 | ship | v2.357.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-08 | deploy | v2.356.0 | 3be84fbe | v745 | Bench | Eco-Thrift - Mainline |
| 2026-12-07 | ship | v2.356.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-07 | deploy | v2.355.0 | 49e4dd81 | 744 | Bench | Eco-Thrift - Mainline |
| 2026-12-07 | ship | v2.355.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-07 | deploy | v2.354.0 | 1b772e85 | 743 | Bench | Eco-Thrift - Mainline |
| 2026-12-07 | ship | v2.354.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-07 | deploy | v2.353.0 | 884aa3fc | 742 | Bench | Eco-Thrift - Mainline |
| 2026-12-07 | ship | v2.353.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-07 | deploy | v2.352.0 | 9e2e6a1f | 741 | Bench | Eco-Thrift - Mainline |
| 2026-12-07 | ship | v2.352.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-07 | deploy | v2.351.0 | 87801969 | 740 | Bench | Eco-Thrift - Mainline |
| 2026-12-07 | ship | v2.351.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-07 | deploy | v2.350.0 | 7868af20 | 739 | Bench | Eco-Thrift - Mainline |
| 2026-12-03 | ship | v2.350.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-03 | deploy | v2.349.0 | aa860995 | 738 | Bench | Eco-Thrift - Mainline |
| 2026-12-02 | ship | v2.349.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-12-02 | deploy | v2.348.0 | ad591213 | 737 | Bench | Eco-Thrift - Mainline |
| 2026-11-30 | ship | v2.348.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-30 | deploy | v2.347.0 | 9341de9a | 736 | Bench | Eco-Thrift - Mainline |
| 2026-11-30 | ship | v2.347.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-30 | deploy | v2.346.0 | c7bf1327 | 735 | Bench | Eco-Thrift - Mainline |
| 2026-11-30 | ship | v2.346.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-30 | deploy | v2.345.0 | 103d3bda | 734 | Bench | Eco-Thrift - Mainline |
| 2026-11-27 | ship | v2.345.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-27 | deploy | v2.344.0 | 52c5c141 | 733 | Bench | Eco-Thrift - Mainline |
| 2026-11-27 | ship | v2.344.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-27 | deploy | v2.343.0 | cbeb3ec0 | 732 | Bench | Eco-Thrift - Mainline |
| 2026-11-25 | ship | v2.343.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-25 | deploy | v2.342.0 | 3781975c | 731 | Bench | Eco-Thrift - Mainline |
| 2026-11-25 | ship | v2.342.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-25 | deploy | v2.341.0 | 173ff192 | 730 | Bench | Eco-Thrift - Mainline |
| 2026-11-25 | ship | v2.341.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-25 | deploy | v2.340.0 | 771b8687 | 729 | Bench | Eco-Thrift - Mainline |
| 2026-11-25 | ship | v2.340.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-25 | deploy | v2.339.0 | 5a98ad1d | 728 | Bench | Eco-Thrift - Mainline |
| 2026-11-25 | ship | v2.339.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-25 | deploy | v2.338.0 | e8ce0476 | 727 | Bench | Eco-Thrift - Mainline |
| 2026-11-25 | ship | v2.338.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-24 | deploy | v2.337.0 | 10dbd7ba | 726 | Bench | Eco-Thrift - Mainline |
| 2026-11-24 | ship | v2.337.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-24 | deploy | v2.336.0 | 4f1b9273 | 725 | Bench | Eco-Thrift - Mainline |
| 2026-11-24 | ship | v2.336.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-24 | deploy | v2.335.0 | e918ebc1 | 724 | Bench | Eco-Thrift - Mainline |
| 2026-11-24 | ship | v2.335.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-24 | deploy | v2.334.0 | db1254d2 | 723 | Bench | Eco-Thrift - Mainline |
| 2026-11-24 | ship | v2.334.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-24 | deploy | v2.333.1 | dd5b3a30 | 722 | Bench | Eco-Thrift - Mainline |
| 2026-11-24 | ship | v2.333.1 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-24 | deploy | v2.333.0 | 6b2bb99c | 721 | Bench | Eco-Thrift - Mainline |
| 2026-11-24 | ship | v2.333.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-24 | deploy | v2.332.1 | 2ffa909a | 720 | Bench | Eco-Thrift - Mainline |
| 2026-11-24 | ship | v2.332.1 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-24 | deploy | v2.332.0 | c2c17c43 | 719 | Bench | Eco-Thrift - Mainline |
| 2026-11-24 | ship | v2.332.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-20 | ship | v2.331.0 | (this version's commit) | — | Bench | └ #185 Phone-first site + scanner (ecothrift.us) |
| 2026-11-20 | deploy | v2.330.0 | 835af42b | 718 | Bench | └ #185 Phone-first site + scanner (ecothrift.us) |
| 2026-11-20 | ship | v2.330.0 | (this version's commit) | — | Bench | └ #185 Phone-first site + scanner (ecothrift.us) |
| 2026-11-20 | deploy | v2.329.0 | c0de0624 | 717 | Bench | Eco-Thrift - Mainline |
| 2026-11-20 | deploy | v2.328.0 | 8eecd0b7 | 716 | Bench | Eco-Thrift - Mainline |
| 2026-11-20 | ship | v2.329.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-20 | ship | v2.328.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-20 | deploy | v2.327.0 | 99194f32 | 715 | Bench | Eco-Thrift - Mainline |
| 2026-11-20 | ship | v2.327.0 | (this version's commit) | — | Bench | └ #185 Phone-first site + scanner (ecothrift.us) |
| 2026-11-20 | deploy | v2.326.0 | 2c32c081 | 714 | Bench | Eco-Thrift - Mainline |
| 2026-11-20 | ship | v2.326.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-20 | deploy | v2.325.0 | da4f8172 | 712 | Bench | Eco-Thrift - Mainline |
| 2026-11-20 | ship | v2.325.0 | (this version's commit) | — | Bench | └ #185 Phone-first site + scanner (ecothrift.us) |
| 2026-11-20 | deploy | v2.324.1 | f50beca2 | 711 | Bench | Eco-Thrift - Mainline |
| 2026-11-20 | ship | v2.324.1 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-20 | deploy | v2.324.0 | 7fdaee62 | 710 | Bench | Eco-Thrift - Mainline |
| 2026-11-20 | ship | v2.324.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-20 | deploy | v2.323.0 | e8c4c76b | 709 | Bench | Eco-Thrift - Mainline |
| 2026-11-20 | ship | v2.323.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-20 | deploy | v2.322.0 | 477f2ac7 | 708 | Bench | Eco-Thrift - Mainline |
| 2026-11-20 | ship | v2.322.0 | (this version's commit) | — | Bench | └ #185 Phone-first site + scanner (ecothrift.us) |
| 2026-11-19 | deploy | v2.321.0 | a823ab0c | 707 | Bench | Eco-Thrift - Mainline |
| 2026-11-19 | ship | v2.321.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-19 | deploy | v2.320.0 | f6344648 | 706 | Bench | Eco-Thrift - Mainline |
| 2026-11-19 | ship | v2.320.0 | (this version's commit) | — | Bench | └ #185 Phone-first site + scanner (ecothrift.us) |
| 2026-11-19 | deploy | v2.319.0 | 14d12ddb | 705 | Bench | Eco-Thrift - Mainline |
| 2026-11-19 | ship | v2.319.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-19 | deploy | v2.318.1 | cfb5fa6f | 704 | Bench | Eco-Thrift - Mainline |
| 2026-11-19 | ship | v2.318.1 | (this version's commit) | — | Bench | └ #185 Phone-first site + scanner (ecothrift.us) |
| 2026-11-19 | deploy | v2.318.0 | ee03f512 | 703 | Bench | Eco-Thrift - Mainline |
| 2026-11-19 | ship | v2.318.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-19 | deploy | v2.317.0 | 3672568a | 702 | Bench | Eco-Thrift - Mainline |
| 2026-11-19 | ship | v2.317.0 | (this version's commit) | — | Bench | BEAST MODE |
| 2026-11-19 | deploy | v2.316.0 | 7af3771c | 701 | Bench | BEAST MODE |
| 2026-11-19 | ship | v2.316.0 | (this version's commit) | — | Bench | BEAST MODE |
| 2026-11-19 | ship | v2.315.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-19 | deploy | v2.314.0 | b06c377b | 699 | Bench | Eco-Thrift - Mainline |
| 2026-11-19 | ship | v2.314.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-19 | deploy | v2.313.0 | 2e17a303 | 698 | Bench | Eco-Thrift - Mainline |
| 2026-11-18 | ship | v2.313.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-18 | deploy | v2.312.0 | 7c13ce4a | 697 | Bench | Eco-Thrift - Mainline |
| 2026-11-17 | ship | v2.312.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-17 | deploy | v2.311.0 | 9ad8e8dd | v696 | Bench | Eco-Thrift - Mainline |
| 2026-11-17 | ship | v2.311.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-17 | deploy | v2.310.0 | 4fa63bb9 | v695 | Bench | Eco-Thrift - Mainline |
| 2026-11-17 | ship | v2.310.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-17 | deploy | v2.309.0 | 7367fbb3 | v694 | Bench | Eco-Thrift - Mainline |
| 2026-11-16 | ship | v2.309.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-16 | deploy | v2.308.0 | eec71769 | 692 | Bench | Eco-Thrift - Mainline |
| 2026-11-16 | ship | v2.308.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-16 | deploy | v2.307.0 | 55969684 | 690 | Bench | Eco-Thrift - Mainline |
| 2026-11-16 | ship | v2.307.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-16 | ship | v2.306.1 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-16 | deploy | v2.306.0 | 4a6d4590 | 688 | Bench | Eco-Thrift - Mainline |
| 2026-11-16 | ship | v2.306.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-16 | deploy | v2.305.0 | 7b341606 | 685 | Bench | Eco-Thrift - Mainline |
| 2026-11-13 | ship | v2.305.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-13 | deploy | v2.304.0 | be839871 | 683 | Bench | Eco-Thrift - Mainline |
| 2026-11-13 | ship | v2.304.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-13 | deploy | v2.303.0 | 285860d0 | 681 | Bench | Eco-Thrift - Mainline |
| 2026-11-13 | ship | v2.303.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-13 | deploy | v2.302.0 | 44eeee08 | 679 | Bench | Eco-Thrift - Mainline |
| 2026-11-13 | ship | v2.302.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-13 | ship | v2.301.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-13 | ship | v2.300.2 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-13 | ship | v2.300.1 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-13 | deploy | v2.300.0 | c09745f7 | 678 | Bench | Eco-Thrift - Mainline |
| 2026-11-13 | ship | v2.300.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-13 | deploy | v2.299.0 | 3e08895b | 676 | Bench | Eco-Thrift - Mainline |
| 2026-11-13 | ship | v2.299.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-13 | deploy | v2.298.0 | 9f68ce1f | 673 | Bench | Eco-Thrift - Mainline |
| 2026-11-13 | ship | v2.298.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-13 | deploy | v2.297.0 | 12d711a2 | 672 | Bench | Eco-Thrift - Mainline |
| 2026-11-13 | ship | v2.297.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-13 | deploy | v2.296.0 | dd1e4f8e | 671 | Bench | Eco-Thrift - Mainline |
| 2026-11-13 | ship | v2.296.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-13 | deploy | v2.295.0 | 80ad212b | 668 | Bench | Eco-Thrift - Mainline |
| 2026-11-13 | ship | v2.295.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-13 | deploy | v2.294.0 | ae77553f | 665 | Bench | Eco-Thrift - Mainline |
| 2026-11-13 | ship | v2.294.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-13 | deploy | v2.293.0 | 3ff40bf1 | 663 | Bench | Eco-Thrift - Mainline |
| 2026-11-13 | ship | v2.293.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-13 | deploy | v2.292.0 | d9de5a3c | 661 | Bench | Eco-Thrift - Mainline |
| 2026-11-13 | ship | v2.292.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-13 | deploy | v2.291.0 | c7c920c6 | 659 | Bench | Eco-Thrift - Mainline |
| 2026-11-12 | ship | v2.291.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-12 | deploy | v2.290.0 | daede270 | 657 | Bench | Eco-Thrift - Mainline |
| 2026-11-12 | ship | v2.290.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-12 | deploy | v2.289.0 | 8cfef1e8 | 655 | Bench | Eco-Thrift - Mainline |
| 2026-11-12 | ship | v2.289.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-12 | deploy | v2.288.0 | f61d8859 | 653 | Bench | Eco-Thrift - Mainline |
| 2026-11-12 | ship | v2.288.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-12 | deploy | v2.287.0 | 671f119d | 651 | Bench | Eco-Thrift - Mainline |
| 2026-11-12 | ship | v2.287.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-12 | deploy | v2.286.0 | 1583df06 | 649 | Bench | Eco-Thrift - Mainline |
| 2026-11-12 | ship | v2.286.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-12 | deploy | v2.285.0 | bb25895e | 647 | Bench | Eco-Thrift - Mainline |
| 2026-11-12 | ship | v2.285.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-12 | deploy | v2.284.0 | 91dd4211 | 646 | Bench | Eco-Thrift - Mainline |
| 2026-11-12 | ship | v2.284.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-12 | deploy | v2.283.0 | f482dbb9 | 644 | Bench | Eco-Thrift - Mainline |
| 2026-11-12 | ship | v2.283.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-12 | deploy | v2.282.0 | 52d60988 | 642 | Bench | Eco-Thrift - Mainline |
| 2026-11-12 | ship | v2.282.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-12 | deploy | v2.281.0 | c6267ac0 | 640 | Bench | Eco-Thrift - Mainline |
| 2026-11-12 | ship | v2.281.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-12 | deploy | v2.280.0 | 2517a3da | 638 | Bench | Eco-Thrift - Mainline |
| 2026-11-12 | ship | v2.280.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-12 | deploy | v2.279.0 | 9994d1e4 | 636 | Bench | Eco-Thrift - Mainline |
| 2026-11-12 | ship | v2.279.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-12 | deploy | v2.278.0 | 37d8238e | 634 | Bench | Eco-Thrift - Mainline |
| 2026-11-12 | ship | v2.278.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-12 | deploy | v2.277.0 | 1da88662 | 632 | Bench | Eco-Thrift - Mainline |
| 2026-11-11 | ship | v2.277.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-11 | deploy | v2.276.0 | c6854ff2 | 630 | Bench | Eco-Thrift - Mainline |
| 2026-11-11 | ship | v2.276.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-11 | deploy | v2.275.0 | cf2dc37e | 628 | Bench | Eco-Thrift - Mainline |
| 2026-11-11 | ship | v2.275.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-11 | deploy | v2.274.1 | 96daf1b2 | v627 | Bench | Eco-Thrift - Mainline |
| 2026-11-11 | ship | v2.274.1 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-11 | deploy | v2.274.0 | fd797f58 | v626 | Bench | Eco-Thrift - Mainline |
| 2026-11-11 | ship | v2.274.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-11 | deploy | v2.273.0 | 2571113b | v625 | Bench | Eco-Thrift - Mainline |
| 2026-11-11 | ship | v2.273.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-11 | deploy | v2.272.3 | 85f7ef1c | v624 | Bench | Eco-Thrift - Mainline |
| 2026-11-11 | ship | v2.272.3 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-11 | deploy | v2.272.2 | cbc0240d | v623 | Bench | Eco-Thrift - Mainline |
| 2026-11-11 | ship | v2.272.2 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-11 | deploy | v2.272.1 | e41e8bd8 | v622 | Bench | Eco-Thrift - Mainline |
| 2026-11-11 | ship | v2.272.1 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-11 | deploy | v2.272.0 | 49671a8a | v621 | Bench | Eco-Thrift - Mainline |
| 2026-11-11 | ship | v2.272.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-10 | ship | v2.271.1 | (this version's commit) | — | Bench | Eco-Thrift - Mainline (docs only, not deployed) |
| 2026-11-10 | deploy | v2.271.0 | 347bacea | v620 | Bench | Eco-Thrift - Mainline |
| 2026-11-10 | ship | v2.271.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-10 | deploy | v2.270.0 | 1f48062e | v619 | Bench | Eco-Thrift - Mainline |
| 2026-11-10 | ship | v2.270.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-10 | deploy | v2.269.3 | a1c441e2 | v618 | Bench | Eco-Thrift - Mainline |
| 2026-11-10 | ship | v2.269.3 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-10 | config | — | — | v617 | Bench | Eco-Thrift - Mainline (four house AI key names added) |
| 2026-11-10 | deploy | v2.269.2 | 53bd86d9 | v616 | Bench | Eco-Thrift - Mainline |
| 2026-11-10 | ship | v2.269.2 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-09 | deploy | v2.269.1 | a28b320f | v615 | Bench | Eco-Thrift - Mainline |
| 2026-11-09 | ship | v2.269.1 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-09 | deploy | v2.269.0 | 556d2132 | v614 | Bench | Eco-Thrift - Mainline |
| 2026-11-09 | ship | v2.269.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-09 | deploy | v2.268.2 | d4a786e1 | v613 | Bench | Eco-Thrift - Mainline |
| 2026-11-09 | ship | v2.268.2 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-09 | deploy | v2.268.1 | bd90d9ed | v612 | Bench | Eco-Thrift - Mainline |
| 2026-11-09 | ship | v2.268.1 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-05 | deploy | v2.267.0 | 6f889dba | v610 | Bench | Eco-Thrift - Mainline |
| 2026-11-06 | ship | v2.268.0 | (this version's commit) | — | Bench | Dash #76 Get manifest (heuristic-thompson-cf0947) |
| 2026-11-05 | ship | v2.267.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-05 | deploy | v2.266.0 | 4bb5123c | v609 | Bench | Eco-Thrift - Mainline |
| 2026-11-05 | ship | v2.266.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-05 | deploy | v2.265.2 | 9512c93a | v608 | Bench | Eco-Thrift - Mainline |
| 2026-11-05 | ship | v2.265.2 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-05 | deploy | v2.265.1 | 4cb01fde | v607 | Bench | Eco-Thrift - Mainline |
| 2026-11-05 | ship | v2.265.1 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-05 | deploy | v2.265.0 | bce0ad5b | v606 | Bench | Eco-Thrift - Mainline |
| 2026-11-05 | ship | v2.265.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-05 | deploy | v2.264.0 | 8844ea8a | v605 | Bench | Eco-Thrift - Mainline |
| 2026-11-05 | ship | v2.264.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-05 | deploy | v2.263.0 | 84b0b1ee | v604 | Bench | Eco-Thrift - Mainline |
| 2026-11-05 | ship | v2.263.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-05 | deploy | v2.262.0 | fa8e6545 | v603 | Bench | Eco-Thrift - Mainline |
| 2026-11-05 | ship | v2.262.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-05 | deploy | v2.261.0 | d156260e | v602 | Bench | Eco-Thrift - Mainline |
| 2026-11-05 | ship | v2.261.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-04 | deploy | v2.260.1 | d8fb6605 | v601 | Bench | Eco-Thrift - Mainline |
| 2026-11-04 | ship | v2.260.1 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-04 | deploy | v2.260.0 | f0c83a8f | v600 | Bench | Eco-Thrift - Mainline |
| 2026-11-04 | ship | v2.260.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-04 | deploy | v2.259.1 | cc6fda13 | v599 | Bench | Eco-Thrift - Mainline |
| 2026-11-04 | ship | v2.259.1 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-04 | deploy | v2.259.0 | c4974722 | v598 | Bench | Eco-Thrift - Mainline |
| 2026-11-04 | ship | v2.259.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-03 | deploy | v2.258.0 | 4831ca94 | v597 | Bench | Eco-Thrift - Mainline |
| 2026-11-03 | ship | v2.258.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-03 | deploy | v2.257.0 | e45022e2 | v596 | Bench | Eco-Thrift - Mainline |
| 2026-11-03 | ship | v2.257.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-03 | deploy | v2.256.0 | 081400c0 | v595 | Bench | Eco-Thrift - Mainline |
| 2026-11-03 | ship | v2.256.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-03 | deploy | v2.255.0 | 1bd37d0f | v594 | Bench | Eco-Thrift - Mainline |
| 2026-11-03 | ship | v2.255.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-03 | deploy | v2.254.0 | 08161b76 | v593 | Bench | Eco-Thrift - Mainline |
| 2026-11-03 | ship | v2.254.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-03 | deploy | v2.253.0 | 60f75b76 | v592 | Bench | Eco-Thrift - Mainline |
| 2026-11-03 | ship | v2.253.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-03 | deploy | v2.252.0 | 00949ce8 | v591 | Bench | Eco-Thrift - Mainline |
| 2026-11-03 | ship | v2.252.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-03 | deploy | v2.251.0 | fb7bf66f | v590 | Bench | Eco-Thrift - Mainline |
| 2026-11-03 | ship | v2.251.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-03 | deploy | v2.250.0 | 068a2197 | v589 | Bench | Eco-Thrift - Mainline |
| 2026-11-03 | ship | v2.250.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-03 | deploy | v2.249.0 | 27261d1a | v588 | Bench | Eco-Thrift - Mainline |
| 2026-11-03 | ship | v2.249.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-03 | deploy | v2.248.1 | 7d6e9d6f | v587 | Bench | Eco-Thrift - Mainline |
| 2026-11-03 | ship | v2.248.1 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-03 | deploy | v2.248.0 | f6fb0eba | v586 | Bench | Eco-Thrift - Mainline |
| 2026-11-03 | ship | v2.248.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-03 | deploy | v2.247.0 | 73d9fe24 | v585 | Bench | Eco-Thrift - Mainline |
| 2026-11-03 | ship | v2.247.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-02 | deploy | v2.246.1 | 7c68670e | v584 | Bench | Eco-Thrift - Mainline |
| 2026-11-02 | ship | v2.246.1 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-02 | deploy | v2.246.0 | bf5dac46 | v583 | Bench | Eco-Thrift - Mainline |
| 2026-11-02 | ship | v2.246.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-02 | deploy | v2.245.0 | d9b6a422 | v582 | Bench | Eco-Thrift - Mainline |
| 2026-11-02 | ship | v2.245.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-02 | deploy | v2.244.0 | 19e8641a | v581 | Bench | Eco-Thrift - Mainline |
| 2026-11-02 | ship | v2.244.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-02 | deploy | v2.243.0 | 838b8b36 | v580 | Bench | Eco-Thrift - Mainline |
| 2026-11-02 | ship | v2.243.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-02 | deploy | v2.242.0 | 06d95575 | v579 | Bench | Eco-Thrift - Mainline |
| 2026-11-02 | ship | v2.242.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-02 | deploy | v2.241.0 | 7f187c17 | v578 | Bench | Eco-Thrift - Mainline |
| 2026-11-02 | ship | v2.241.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-02 | deploy | v2.240.0 | f656460b | v577 | Bench | Eco-Thrift - Mainline |
| 2026-11-02 | ship | v2.240.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-02 | deploy | v2.239.1 | ce3d033e | v576 | Bench | Eco-Thrift - Mainline |
| 2026-11-02 | ship | v2.239.1 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-02 | deploy | v2.239.0 | fc6a56ee | v575 | Bench | Eco-Thrift - Mainline |
| 2026-11-02 | ship | v2.239.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-02 | deploy | v2.238.0 | bfe409e2 | v574 | Bench | Eco-Thrift - Mainline |
| 2026-11-02 | ship | v2.238.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-02 | deploy | v2.237.0 | 304cdd94 | v573 | Bench | Eco-Thrift - Mainline |
| 2026-11-02 | ship | v2.237.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-02 | deploy | v2.236.0 | fb90c9b5 | v572 | Bench | Eco-Thrift - Mainline |
| 2026-11-02 | ship | v2.236.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-02 | deploy | v2.235.0 | 6c7d897e | v571 | Bench | Eco-Thrift - Mainline |
| 2026-11-02 | ship | v2.235.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-02 | deploy | v2.234.1 | ee025ef3 | v570 | Bench | Eco-Thrift - Mainline |
| 2026-11-02 | ship | v2.234.1 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-02 | deploy | v2.234.0 | 8777f1dc | v569 | Bench | Eco-Thrift - Mainline |
| 2026-11-02 | ship | v2.234.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-02 | deploy | v2.233.1 | 203e553f | v566 | Bench | Eco-Thrift - Mainline |
| 2026-11-02 | ship | v2.233.1 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-11-02 | deploy | v2.233.0 | bdbf7282 | v565 | Bench | Eco-Thrift - Mainline |
| 2026-11-02 | ship | v2.233.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-31 | deploy | v2.232.4 | 3de9ffd8 | v564 | Bench | Eco-Thrift - Mainline |
| 2026-10-31 | ship | v2.232.4 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-29 | deploy | v2.232.3 | 5480241a | v562 | Bench | Eco-Thrift - Mainline |
| 2026-10-29 | ship | v2.232.3 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-28 | deploy | v2.232.1 | b97e40e5 | v561 | Bench | Eco-Thrift - Mainline |
| 2026-10-28 | ship | v2.232.1 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-28 | deploy | v2.232.0 | 1b09c035 | v560 | Bench | Eco-Thrift - Mainline |
| 2026-10-28 | ship | v2.232.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-28 | deploy | v2.231.0 | a78cf34e | v559 | Bench | Eco-Thrift - Mainline |
| 2026-10-28 | ship | v2.231.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-28 | deploy | v2.230.0 | 45600bce | v558 | Bench | Eco-Thrift - Mainline |
| 2026-10-28 | ship | v2.230.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-28 | deploy | v2.229.1 | 6a8fc180 | v557 | Bench | Eco-Thrift - Mainline |
| 2026-10-28 | ship | v2.229.1 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-28 | deploy | v2.229.0 | a255df89 | v556 | Bench | Eco-Thrift - Mainline |
| 2026-10-28 | ship | v2.229.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-28 | deploy | v2.228.0 | 9f11c4f1 | v555 | Bench | Eco-Thrift - Mainline |
| 2026-10-28 | ship | v2.228.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-28 | deploy | v2.227.0 | 0efc1ec5 | v554 | Bench | Eco-Thrift - Mainline |
| 2026-10-28 | ship | v2.227.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-28 | deploy | v2.226.1 | f04269fa | v553 | Bench | Eco-Thrift - Mainline |
| 2026-10-28 | ship | v2.226.1 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-28 | deploy | v2.226.0 | 8a5076ce | v552 | Bench | Eco-Thrift - Mainline |
| 2026-10-28 | ship | v2.226.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-28 | deploy | v2.225.1 | c39fd199 | v551 | Bench | Eco-Thrift - Mainline |
| 2026-10-28 | ship | v2.225.1 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-28 | deploy | v2.225.0 | 36544066 | v550 | Bench | Eco-Thrift - Mainline |
| 2026-10-28 | ship | v2.225.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-28 | deploy | v2.224.0 | b43339fa | v549 | Bench | Eco-Thrift - Mainline |
| 2026-10-28 | ship | v2.224.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-28 | deploy | v2.223.0 | 6dd83cf6 | v548 | Bench | Eco-Thrift - Mainline |
| 2026-10-28 | ship | v2.223.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-28 | deploy | v2.222.0 | ef3cd996 | v547 | Bench | Eco-Thrift - Mainline |
| 2026-10-28 | ship | v2.222.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-28 | deploy | v2.221.1 | a0f23d85 | v546 | Bench | Eco-Thrift - Mainline |
| 2026-10-28 | ship | v2.221.1 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-26 | deploy | v2.221.0 | e31e9580 | v545 | Bench | Eco-Thrift - Mainline |
| 2026-10-26 | ship | v2.221.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-26 | deploy | v2.220.0 | 9c1d41bb | v544 | Bench | Eco-Thrift - Mainline |
| 2026-10-26 | ship | v2.220.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-26 | deploy | v2.219.0 | 43067a73 | v543 | Bench | Eco-Thrift - Mainline |
| 2026-10-26 | ship | v2.219.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-26 | deploy | v2.218.0 | c10a1e81 | v542 | Bench | Eco-Thrift - Mainline |
| 2026-10-26 | ship | v2.218.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-26 | deploy | v2.217.0 | 3d44d534 | v541 | Bench | Eco-Thrift - Mainline |
| 2026-10-26 | ship | v2.217.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-26 | deploy | v2.216.0 | 038e014a | v540 | Bench | Eco-Thrift - Mainline |
| 2026-10-26 | ship | v2.216.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-26 | deploy | v2.215.2 | 3316fc51 | v539 | Bench | Eco-Thrift - Mainline |
| 2026-10-26 | ship | v2.215.2 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-22 | deploy | v2.215.1 | e848586a | v538 | Bench | Eco-Thrift - Mainline |
| 2026-10-22 | ship | v2.215.1 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-22 | deploy | v2.215.0 | f1888ed8 | v537 | Bench | Eco-Thrift - Mainline |
| 2026-10-22 | ship | v2.215.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-22 | deploy | v2.214.1 | 3fc6b210 | v536 | Bench | Eco-Thrift - Mainline |
| 2026-10-22 | ship | v2.214.1 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-22 | deploy | v2.214.0 | a4bfb4e5 | v535 | Bench | Eco-Thrift - Mainline |
| 2026-10-22 | ship | v2.214.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-22 | deploy | v2.213.0 | 28558c38 | v534 | Bench | Eco-Thrift - Mainline |
| 2026-10-22 | ship | v2.213.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-22 | deploy | v2.212.0 | 37ae4ee4 | v533 | Bench | Eco-Thrift - Mainline |
| 2026-10-22 | ship | v2.212.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-22 | deploy | v2.211.0 | 2dadac71 | v532 | Bench | Eco-Thrift - Mainline |
| 2026-10-22 | ship | v2.211.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-22 | deploy | v2.210.2 | b91348b2 | v531 | Bench | Eco-Thrift - Mainline |
| 2026-10-22 | ship | v2.210.2 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-22 | deploy | v2.210.1 | 7485f469 | v530 | Bench | Eco-Thrift - Mainline |
| 2026-10-22 | ship | v2.210.1 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-22 | deploy | v2.210.0 | c69933fd | v529 | Bench | Eco-Thrift - Mainline |
| 2026-10-22 | ship | v2.210.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-22 | deploy | v2.209.1 | 2cd5447a | v528 | Bench | Eco-Thrift - Mainline |
| 2026-10-22 | ship | v2.209.1 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-22 | deploy | v2.209.0 | 99795efb | v527 | Bench | Eco-Thrift - Mainline |
| 2026-10-22 | ship | v2.209.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-22 | deploy | v2.208.0 | 1d001d7e | v526 | Bench | Eco-Thrift - Mainline |
| 2026-10-22 | ship | v2.208.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-22 | deploy | v2.207.1 | 4368bad2 | v525 | Bench | Eco-Thrift - Mainline |
| 2026-10-22 | ship | v2.207.1 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-21 | deploy | v2.207.0 | 08bc6cc9 | v524 | Bench | Eco-Thrift - Mainline |
| 2026-10-21 | ship | v2.207.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-21 | deploy | v2.206.0 | f2799de5 | v523 | Bench | Eco-Thrift - Mainline |
| 2026-10-21 | ship | v2.206.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-21 | deploy | v2.205.1 | 285508b9 | v522 | Bench | Eco-Thrift - Mainline |
| 2026-10-21 | ship | v2.205.1 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-21 | deploy | v2.205.0 | 0a9eba63 | v521 | Bench | Eco-Thrift - Mainline |
| 2026-10-21 | ship | v2.205.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-21 | deploy | v2.204.0 | a63a746a | v520 | Bench | Eco-Thrift - Mainline |
| 2026-10-21 | ship | v2.204.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-21 | deploy | v2.203.0 | 530c56c6 | v519 | Bench | Eco-Thrift - Mainline |
| 2026-10-21 | ship | v2.203.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-21 | deploy | v2.202.0 | f741d8af | v518 | Bench | Eco-Thrift - Mainline |
| 2026-10-21 | ship | v2.202.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-21 | deploy | v2.201.0 | bf962632 | v517 | Bench | Eco-Thrift - Mainline |
| 2026-10-21 | ship | v2.201.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-21 | deploy | v2.200.0 | 0f1eb869 | v516 | Bench | Eco-Thrift - Mainline |
| 2026-10-21 | ship | v2.200.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-21 | deploy | v2.199.0 | 24812795 | v515 | Bench | Eco-Thrift - Mainline |
| 2026-10-21 | ship | v2.199.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-21 | deploy | v2.198.0 | 17e3946b | v514 | Bench | Eco-Thrift - Mainline |
| 2026-10-21 | ship | v2.198.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-21 | deploy | v2.197.0 | cf8f83cd | v513 | Bench | Eco-Thrift - Mainline |
| 2026-10-21 | ship | v2.197.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-21 | deploy | v2.196.0 | 406730a7 | v512 | Bench | Eco-Thrift - Mainline |
| 2026-10-21 | ship | v2.196.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-21 | deploy | v2.195.0 | 9080a62c | v511 | Bench | Eco-Thrift - Mainline |
| 2026-10-21 | ship | v2.195.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-21 | deploy | v2.194.0 | 397f3828 | v510 | Bench | Eco-Thrift - Mainline |
| 2026-10-21 | ship | v2.194.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-21 | deploy | v2.193.1 | 72a8c8c9 | v509 | Bench | Eco-Thrift - Mainline |
| 2026-10-21 | ship | v2.193.1 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-21 | deploy | v2.193.0 | 24c0439d | v508 | Bench | Eco-Thrift - Mainline |
| 2026-10-21 | ship | v2.193.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-21 | deploy | v2.192.0 | 258745c6 | v507 | Bench | Eco-Thrift - Mainline |
| 2026-10-21 | ship | v2.192.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-21 | deploy | v2.191.0 | ba73d89a | v506 | Bench | Eco-Thrift - Mainline |
| 2026-10-21 | ship | v2.191.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-21 | deploy | v2.190.0 | fd9ed5aa | v505 | Bench | Eco-Thrift - Mainline |
| 2026-10-21 | ship | v2.190.0 | (this version's commit) | — | Bench | Eco-Thrift - Mainline |
| 2026-10-21 | deploy | v2.189.3 (with v2.189.2) | ab05d92c | v504 | Bench | Adopt house standard D21 (machines, relative paths) |
| 2026-10-21 | ship | v2.189.3 | (this version's commit) | — | Bench | Adopt house standard D21 (machines, relative paths) |
| 2026-02-13 … 2026-10-21 | history | v1.0.0–v2.189.2 | — | — | Bench | (before this log) |
