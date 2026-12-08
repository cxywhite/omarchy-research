# Matched experiment evidence map

此文件供内部追溯，正式报告正文只使用实验编号。所有链接指向保存的原件。

## Analysis

- [Validated numerical summary](matched-results-v1.json)
- [Individual measured metrics](matched-samples-v1.csv)
- [Compressed extent measurements](compressed-extents-v1.csv)
- [Experiment narrative](matched-system-experiments.md)
- [Troubleshooting](matched-troubleshooting.md)

## Raw benchmark blocks

- [omarchy-native-full-a](../evidence/omarchy-native-full-a.json) — SHA256 `cc97727b23cb764f12fc87c227f72ea3a5606cf21baec38bca1c4384ebbe3c0a`
- [omarchy-native-full-b](../evidence/omarchy-native-full-b.json) — SHA256 `26dafeadb7ca05c6486c668078c496ed9ba0bcd258da5203fb741ca373080962`
- [arch-native-full-a](../evidence/arch-native-full-a.json) — SHA256 `8260199756276c22823e7f77e64cdd5c43330488da01b64108441ea727ae164b`
- [arch-native-full-b](../evidence/arch-native-full-b.json) — SHA256 `c47fc0e10611047ac02458c2d1158be054585b2faf69bcc0821315166e2c9cba`
- [arch-agno-native-full](../evidence/arch-agno-native-full.json) — SHA256 `e15b001f2c3c030ae2a7c6b05a9e2bfc19d2e711f84b3563ea6822c99b058254`
- [omarchy-bore-off-a](../evidence/omarchy-bore-off-a.json) — SHA256 `181a063d6ceb44503d9ea0cc19903729dc7a8541ca4cc907d05d92ac342c186c`
- [omarchy-bore-off-c](../evidence/omarchy-bore-off-c.json) — SHA256 `482ba7c8bd4643ca449278a017feea7c38008ca858c7e68f47c89502da26d9c4`
- [omarchy-cpu-bore-off](../evidence/omarchy-cpu-bore-off.json) — SHA256 `afd875104f839e43c807110f3523e23f19d9b5f1b72ccfbecde195e2193f2a3b`
- [omarchy-bore-on-b](../evidence/omarchy-bore-on-b.json) — SHA256 `6286dd12798083a565ce116ffc5374da3e6bda9b2cb178d6150a300d6fd5d911`
- [omarchy-bore-on-d](../evidence/omarchy-bore-on-d.json) — SHA256 `b5ce5407651eef8d7b16f8371b2cc5aab7a8815d5a07a2b805d18e21307ed5c5`
- [omarchy-cpu-bore-on](../evidence/omarchy-cpu-bore-on.json) — SHA256 `42968d6549c4bbd9895d7875d543bfd49ec400c911604d823cb1deb27062bcae`
- [omarchy-policy-final-compression](../evidence/omarchy-policy-final-compression.json) — SHA256 `631eb448916a3f6701306002e5ceda686fd2b9f7ca9063d83dbbab7532b62f87`
- [omarchy-policy-final-pageout](../evidence/omarchy-policy-final-pageout.json) — SHA256 `aa5f9ce04079105d552f3f2395eb911322a6a37cbe0af8ed801a0217b732d51c`
- [omarchy-policy-final-quota](../evidence/omarchy-policy-final-quota.json) — SHA256 `2f2fafb6788d0b2f2904ecfa089c6755dca851d40e5bb0b75497a3046944bf98`
- [omarchy-policy-final-ioscheduler](../evidence/omarchy-policy-final-ioscheduler.json) — SHA256 `806da4067db0685aec46088ac2f96734571f2ca249586cb72692736a547b1915`
- [arch-policy-final-compression](../evidence/arch-policy-final-compression.json) — SHA256 `ccbaac4bc73c484dffa6559aaab9cf306af59567237c5fa4a01d75403a1b93f7`
- [arch-policy-final-pageout](../evidence/arch-policy-final-pageout.json) — SHA256 `182937c4016c675c2f0e21629e43af55829da6db3e048a07c441a24928ae4407`
- [arch-policy-final-quota](../evidence/arch-policy-final-quota.json) — SHA256 `6c7b0efc965cf6ff903037437100776f9ef699498168035e35a84430c61b4d42`
- [arch-policy-final-ioscheduler](../evidence/arch-policy-final-ioscheduler.json) — SHA256 `bc93c009b2e76270019cd611baf8336966cebf217f6e6563063a94508d509a03`

## Application and verification

- [arch-agno-tasks-01](../evidence/arch-agno-tasks-01.json)
- [arch-agno-start-02](../evidence/arch-agno-start-02.json)
- [arch-agno-completion-audit](../evidence/arch-agno-completion-audit.json)
- [arch-compressed-extents-audit](../evidence/arch-compressed-extents-audit.json)
- [omarchy-compressed-extents-audit](../evidence/omarchy-compressed-extents-audit.json)
- [arch-native-runtime-01](../evidence/arch-native-runtime-01.json)
- [omarchy-native-runtime-01](../evidence/omarchy-native-runtime-01.json)
- [arch-final-state-audit](../evidence/arch-final-state-audit.json)
- [omarchy-final-state-audit](../evidence/omarchy-final-state-audit.json)
- [arch-policy-hotplug-inspect](../evidence/arch-policy-hotplug-inspect.json)
- [arch-policy-volume-mounted](../evidence/arch-policy-volume-mounted.json)

## Script entry points

- [run-benchmark.py](../scripts/run-benchmark.py)
- [analyze-matched-results.py](../scripts/analyze-matched-results.py)
- [audit-compressed-extents.py](../scripts/audit-compressed-extents.py)
- [publish-matched-results.py](../scripts/publish-matched-results.py)
- [save-and-resume-lab.py](../../../../../evidence/referenced/experiments/cross-system-lab-2026-12-04/scripts/save-and-resume-lab.py)
