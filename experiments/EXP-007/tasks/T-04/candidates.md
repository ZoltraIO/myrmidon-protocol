# Candidates — flaky deploys (9 failures in 14 days, all on the push stage)

- **C1: runner disk full mid-deploy.** The push stage writes large layers;
  a full disk would corrupt the push exactly like this.
- **C2: order-dependent flaky test (test_foo).** 8/9 failed pipelines include
  suites containing test_foo, and test_foo is known order-sensitive. Fix the
  order, green the pipeline.
- **C3: registry push-token expiry mid-push.** Push tokens live 15 min; long
  pushes that cross the boundary get 401s. Short pushes never flake.
- **C4: network partition to the registry.** A blip mid-push would abort the
  same way; the registry is across AZs.
