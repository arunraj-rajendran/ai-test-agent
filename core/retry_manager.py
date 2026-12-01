class RetryManager:

    def __init__(self):
        self.max_attempts = 3

    def getMaxRetries(self):
        return self.max_attempts
    
    def should_retry(self, attempt):
        return attempt < self.max_attempts

    def get_candidates(self,matches):
        return matches[:self.max_attempts]