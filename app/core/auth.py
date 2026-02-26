import streamlit as st

def maybe_basic_auth_gate(cfg):
    enabled = (str(cfg.basic_auth_enabled).lower() == "true")
    if not enabled:
        return

    try:
        import streamlit_authenticator as stauth
    except Exception:
        st.error("streamlit-authenticator not installed but BASIC_AUTH_ENABLED=true.")
        st.stop()

    names = ["Admin"]
    usernames = [cfg.basic_auth_username]
    passwords = [cfg.basic_auth_password]

    hasher = stauth.Hasher(passwords).generate()
    authenticator = stauth.Authenticate(
        {"credentials": {"usernames": {usernames[0]: {"name": names[0], "password": hasher[0]}}}},
        "recruiter_copilot_auth",
        "recruiter_copilot_cookie",
        cookie_expiry_days=1,
    )

    name, authentication_status, username = authenticator.login("Login", "main")

    if authentication_status is False:
        st.error("Invalid username/password")
        st.stop()
    if authentication_status is None:
        st.stop()