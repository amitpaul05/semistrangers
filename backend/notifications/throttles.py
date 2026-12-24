from rest_framework.throttling import UserRateThrottle


class PushDeviceThrottle(UserRateThrottle):
    scope = "push_device"
