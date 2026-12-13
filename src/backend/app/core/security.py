from uuid import UUID

DEV_TEST_USER_ID = UUID("11111111-1111-1111-1111-111111111111")

def get_current_user_id() -> UUID:
    return DEV_TEST_USER_ID