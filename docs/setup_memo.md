# FINLENS | Setup check • 27 December 2026

**Question** — Do Python and SQL apply each percentage to the correct starting amount?

![Synthetic example. The value rises from 100 to 110 and falls to 99.](example.svg)

**Evidence** — Both calculations returned 110 and then 99 in the Linux test. A separate test with an intentionally different SQL input failed as expected.

**Interpretation** — A 10% gain on 100 adds 10. A 10% loss on 110 takes away 11. The net loss is 1% of the original amount. Adding the two percentages would incorrectly suggest zero change.

**Read the chart** — The dashed line marks 100. How far below it does the last point sit?

**Viva** — Why multiply growth factors? Each percentage applies to the balance left by the previous change.

**Limitation** — This synthetic check covers two observations. It says nothing about source quality or market performance. The Windows run is still pending.
