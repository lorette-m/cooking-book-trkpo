DO $$
BEGIN
    IF current_database() <> 'recipes_boundary' THEN
        RAISE EXCEPTION 'Expected recipes_boundary';
    END IF;
    TRUNCATE users, recipes RESTART IDENTITY CASCADE;
END $$;
