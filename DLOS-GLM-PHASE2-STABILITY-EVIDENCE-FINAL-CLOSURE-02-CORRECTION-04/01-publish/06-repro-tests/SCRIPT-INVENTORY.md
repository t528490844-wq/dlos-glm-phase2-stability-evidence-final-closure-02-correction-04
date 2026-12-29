# CORRECTION-03 脚本 SHA-256 清单

- 运行环境：Python `3.13.14`，仅标准库，无第三方依赖
- 全部脚本自定位项目根目录，无硬编码用户名/桌面/绝对路径：`true`

| 脚本 | 字节 | SHA-256 | 版本 | 实际执行退出码 |
|---|---:|---|---|---|
| `02-scripts/c3_p0_freeze_input.py` | 4948 | `c4ede42af6375680ac2119b8c9d02ebc4c9930fda58d3ed5d5c4458712ab071c` | `c3_p0_freeze_input.py/1.0` | - |
| `02-scripts/c3_p1_run_repro_tests.py` | 7545 | `f593bd453859842dc28b69ca38e09f309e61ea2d6d691ef4e607564ceab49659` | `c3_p1_run_repro_tests.py/1.0` | - |
| `02-scripts/c3_p2_write_reports.py` | 17066 | `607ec438d53e34942cedc84adecf1c4937b4bd544e456f58b3d0667970806c5e` | `c3_p2_write_reports.py/1.1-deployment-gated` | - |
| `02-scripts/c3_p3_build_archive.py` | 6855 | `ce34049be5517962bb566a126459e983a2ec9498b85fbfe6c38294f7b8c3f00f` | `c3_p3_build_archive.py/1.1-strict-dag` | - |
| `02-scripts/c3_p4_deploy_verify.py` | 11865 | `b03ce95d171c1724dc34e1fe95f7cf24497c52b0268aa0ef3753402487e647e2` | `c3_p4_deploy_verify.py/1.2-final-dag` | - |
| `02-scripts/p0_freeze_input.py` | 10932 | `658a0c1027ab1e64232b98d6a91a187ca091aa83209ccf89e62e20df12035c82` | `p0_freeze_input.py/1.0` | - |
| `02-scripts/p1_generate_publish.py` | 8948 | `346eaf2d302f94953b06db30a36bd26891ae3b162e362c59f5f4b06c71e75fd0` | `p1_generate_publish.py/1.0` | - |
| `02-scripts/p2_generate_publish_manifest.py` | 8592 | `efe4944b2306e936ad0edb4fe5f0f90b973a212c4563ad75f5ceed914a482689` | `p2_generate_publish_manifest.py/1.0` | - |
| `02-scripts/p3_build_final_archive.py` | 3851 | `760602af439401edb3965fc353805188131c79e73a1562a43dde923d6e75339d` | `p3_build_final_archive.py/1.0` | - |
| `02-scripts/p4_verify_archive.py` | 9472 | `481c6ccb89e921b63d37f0cbdaa0e0d8b04c8d4744944d09ae6e8b3433c08478` | `p4_verify_archive.py/2.0-portable` | - |
| `02-scripts/p5_generate_external_identity.py` | 10267 | `43d3c4b40db11eb9274f03b2b27f823aa5daef66a581b30f3e969e1c51f1829c` | `p5_generate_external_identity.py/1.0` | - |
| `02-scripts/p6_deploy_and_verify.py` | 11441 | `36226539afd83e1303df220f9115bc78975f4e0a39b8fb7e93963380148e1251` | `p6_deploy_and_verify.py/1.0` | - |
| `02-scripts/p7_write_reports.py` | 9835 | `5bbbdd63934a1b666c8f941d049f5537f0e26f68ac793faf2be7c1a1926c938e` | `p7_write_reports.py/1.0` | - |
| `02-scripts/p8_write_delivery_docs.py` | 5618 | `53f7224da58edd919dc792c808fecd1bf06a4f88a401f2523eb1a562e751d5b8` | `p8_write_delivery_docs.py/1.0` | - |
| `02-scripts/portable_paths.py` | 6213 | `268a3374ab912568a438984114f35799e3eecc8f0d01af0c2e53fe9e4c18810a` | `1.0-portable` | - |
| `02-scripts/run_all_verifications.py` | 13257 | `2c683b32f9e6c570d4d3f6f8c5e400576c9fd175bdfabc2845c3f0d50bcd3490` | `run_all_verifications.py/2.0-portable` | 0 |
