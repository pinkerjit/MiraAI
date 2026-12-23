        self.password_patch.start()
        # The in-memory limiter is process-global; isolate each test's client
        # so requests from earlier tests cannot cause unrelated 429 responses.
        mira._rate_buckets.clear()
        self.client = TestClient(mira.app)