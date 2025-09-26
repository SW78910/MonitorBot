

class URLs:
    def __init__(self) -> None:
        self.base: str = "http://0.0.0.0:5004"
        self.kameleo_profiles: str = self.base + "/v1/profiles/kameleo"
        self.kameleo_vgg: str = self.base + "/v1/vgg/kameleo"

