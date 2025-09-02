

class URLs:
    def __init__(self) -> None:
        self.base: str = "http://0.0.0.0:5004"
        self.profiles: str = self.base + "/v1/profiles"
        self.vgg: str = self.base + "/v1/vgg"

