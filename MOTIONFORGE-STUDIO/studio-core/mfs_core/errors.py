class StudioError(Exception):
    """An expected failure with a message meant for the person using the studio."""


class ApprovalRequired(StudioError):
    pass


class SourceTampered(StudioError):
    pass
