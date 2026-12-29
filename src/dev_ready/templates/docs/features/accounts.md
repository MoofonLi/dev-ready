# Accounts

People sign up, log in, recover a forgotten password by email, and change their own details; an administrator manages all users.

- **Opens at**: `/signup`, signed out
- **Works when**: after "Sign Up", the login page opens, and the new email and password log in there.

- **Opens at**: `/login`, signed out
- **Works when**: after "Log In", the dashboard says "Welcome back, nice to see you again!"; a wrong password shows "Incorrect email or password".

- **Opens at**: `/recover-password`, signed out, by "Forgot your password?" on the login page
- **Works when**: after "Continue", the page says "Password recovery email sent successfully", and an email with a link arrives.

- **Opens at**: `/reset-password`, signed out, by the link in the recovery email
- **Works when**: after "Reset Password", the page says "Password updated successfully", and the new password logs in.

- **Opens at**: `/settings`, signed in, by "User Settings" in the user menu
- **Works when**: "My profile" saves a new name or email with "User updated successfully", "Password" saves a new password, and "Danger zone" deletes the account and logs out.

- **Opens at**: `/admin`, as an administrator, by "Admin" in the sidebar
- **Works when**: the list shows the users with their role, and "Add User", "Edit User", and "Delete User" change it.

- **Watch out**: a signed-in person who opens a signed-out page lands on the dashboard, and so does anyone but an administrator at `/admin`. Password recovery gives the same answer for an unknown email, but sends nothing. Administrators cannot delete their own account.

- **Code**: `backend/app/api/routes/login.py`, `backend/app/api/routes/users.py`, `frontend/src/hooks/useAuth.ts`, `frontend/src/components/UserSettings/`, `frontend/src/components/Admin/`
