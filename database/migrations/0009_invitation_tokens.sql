-- Encrypted invitation token, so a pending link can be shown again to the inviter.
ALTER TABLE invitations ADD COLUMN token_enc TEXT;
