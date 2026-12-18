--------------------- ENUM ---------------------

CREATE TYPE gender_type AS ENUM ('Male', 'Female', 'Other');
CREATE TYPE type_of_interaction AS ENUM ('Liked', 'Viewed', 'Blocked', 'Reported', 'Unliked');



--------------------- TABLES ---------------------

--- users ---
CREATE TABLE IF NOT EXISTS users (
  id UUID DEFAULT gen_random_uuid(),
  email VARCHAR(255) UNIQUE NOT NULL,
  username VARCHAR(50) UNIQUE NOT NULL,
  last_name VARCHAR(50) NOT NULL,
  first_name VARCHAR(50) NOT NULL,
  password VARCHAR(255) NOT NULL,
  last_connection DATE,
  is_online BOOLEAN DEFAULT false,
  signaled INTEGER DEFAULT 0,
  is_verified BOOLEAN DEFAULT false,
  verif_token_hash VARCHAR(255),
  verif_token_expires TIMESTAMP,


  --- PK ---
  PRIMARY KEY (id)
);


--- Profiles ---
CREATE TABLE IF NOT EXISTS userProfile(
  user_id UUID UNIQUE,
  age DATE,
  gender gender_type DEFAULT 'Other',
  gender_pref gender_type[] DEFAULT '{Male, Female}',
  bio TEXT,
  picture_profile_index INT,
  popularity INT DEFAULT 0,
  localisation VARCHAR(255) DEFAULT NULL,
  tags INT[],

  --- Constraint --- 
  CONSTRAINT fk_user
    FOREIGN KEY (user_id) 
    REFERENCES users(id) 
    ON DELETE CASCADE
);


--- pictures ---
CREATE TABLE IF NOT EXISTS pictures (
  index INT NOT NULL,
  user_id UUID NOT NULL,
  url VARCHAR(255) NOT NULL,

  --- Constraint ---
  CONSTRAINT fk_user
    FOREIGN KEY (user_id)
    REFERENCES users(id)
    ON DELETE CASCADE,

  CONSTRAINT pk_pictures
    PRIMARY KEY (user_id, index)
);


--- interactions ---
CREATE TABLE IF NOT EXISTS interactions (
  id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
  from_user_id UUID NOT NULL,
  to_user_id UUID NOT NULL,
  which_interaction type_of_interaction NOT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

  --- Constraint ---
  CONSTRAINT fk_from_user
    FOREIGN KEY (from_user_id)
    REFERENCES users(id)
    ON DELETE CASCADE,
  
  CONSTRAINT fk_to_user
    FOREIGN KEY (to_user_id)
    REFERENCES users(id)
    ON DELETE CASCADE
);

---- MATCHES ---- 
CREATE TABLE IF NOT EXISTS matches (
    id UUID DEFAULT gen_random_uuid(),
    user_low_id UUID NOT NULL,
    user_high_id UUID NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

  --- PK ---
    PRIMARY KEY (id),

  --- Constraint ---
    CONSTRAINT fk_low_user
        FOREIGN KEY (user_low_id)
        REFERENCES users(id)
        ON DELETE CASCADE,

    CONSTRAINT fk_high_user
        FOREIGN KEY (user_high_id)
        REFERENCES users(id)
        ON DELETE CASCADE,

    CONSTRAINT unique_match_relation
        UNIQUE (user_low_id, user_high_id),

    CONSTRAINT unique_match_low
        UNIQUE (id, user_low_id),

    CONSTRAINT unique_match_high
        UNIQUE (id, user_high_id)
);

--- CHAT --- 
CREATE TABLE IF NOT EXISTS chat (
  id UUID NOT NULL,
  from_user_id UUID NOT NULL,
  message VARCHAR NOT NULL,
  sended_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  is_read BOOLEAN DEFAULT false,

  --- Constraint --- 
  CONSTRAINT fk_chat_id
    FOREIGN KEY (id) 
    REFERENCES matches(id) 
    ON DELETE CASCADE
);

---- BLOCKED -----
CREATE TABLE IF NOT EXISTS blocked (
  user_id UUID NOT NULL,
  user_id_blocked UUID NOT NULL,

  --- Constraint ---
  CONSTRAINT fk_user
    FOREIGN KEY (user_id)
    REFERENCES users(id)
    ON DELETE CASCADE,
  
  CONSTRAINT fk_user_blocked
    FOREIGN KEY (user_id_blocked)
    REFERENCES users(id)
    ON DELETE CASCADE,

  CONSTRAINT unique_block_relation
    UNIQUE (user_id, user_id_blocked)
);


---- TAGS ----
CREATE TABLE IF NOT EXISTS tags (
  id SERIAL PRIMARY KEY,
  label VARCHAR(25) UNIQUE
);

---- LOCALISATION ----
CREATE TABLE IF NOT EXISTS localisation (
  user_id UUID PRIMARY KEY UNIQUE,
  street VARCHAR(150),
  district VARCHAR(150),
  city VARCHAR(150) NOT NULL,
  postcode VARCHAR(5) NOT NULL,
  department VARCHAR(150) NOT NULL,
  lat FLOAT NOT NULL,
  long FLOAT NOT NULL,
  gps_consent BOOLEAN NOT NULL DEFAULT TRUE,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  
  --- Foreign Key ---
  CONSTRAINT fk_user
    FOREIGN KEY (user_id)
    REFERENCES users(id)
    ON DELETE CASCADE,
  
  --- Validation Constraints ---
  CONSTRAINT chk_user_latitude
    CHECK (lat BETWEEN -90 AND 90),
  
  CONSTRAINT chk_user_longitude
    CHECK (long BETWEEN -180 AND 180)
);


CREATE OR REPLACE FUNCTION check_chat_from_user()
RETURNS TRIGGER AS $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM matches m
        WHERE m.id = NEW.id
          AND (
              m.user_low_id = NEW.from_user_id
              OR m.user_high_id = NEW.from_user_id
          )
    ) THEN
        RAISE EXCEPTION
            'from_user_id must be one of the two users in this match';
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_check_chat_from_user
BEFORE INSERT OR UPDATE ON chat
FOR EACH ROW
EXECUTE FUNCTION check_chat_from_user();


--------------------------------------------------
-- CALCUL DE LA POPULARITÉ
--------------------------------------------------

CREATE OR REPLACE FUNCTION calculate_user_popularity(p_user_id UUID)
RETURNS INTEGER AS $$
DECLARE
    v_score NUMERIC;
BEGIN
    SELECT
        COUNT(*) FILTER (
            WHERE which_interaction = 'Liked'
        ) * 5
        +
        COUNT(*) FILTER (
            WHERE which_interaction = 'Viewed'
        ) * 0.2
        -
        COUNT(*) FILTER (
            WHERE which_interaction = 'Blocked'
        ) * 10
        -
        COUNT(*) FILTER (
            WHERE which_interaction = 'Reported'
        ) * 20
    INTO v_score
    FROM interactions
    WHERE to_user_id = p_user_id;

    RETURN GREATEST(ROUND(v_score), 0)::INTEGER;
END;
$$ LANGUAGE plpgsql;


--------------------------------------------------
-- MISE À JOUR AUTOMATIQUE DU PROFIL
--------------------------------------------------

CREATE OR REPLACE FUNCTION update_user_popularity()
RETURNS TRIGGER AS $$
BEGIN

    -- INSERT ou UPDATE
    IF TG_OP IN ('INSERT', 'UPDATE') THEN

        UPDATE userProfile
        SET popularity = calculate_user_popularity(NEW.to_user_id)
        WHERE user_id = NEW.to_user_id;

    END IF;

    -- DELETE ou changement de destinataire
    IF TG_OP = 'DELETE'
       OR (
           TG_OP = 'UPDATE'
           AND OLD.to_user_id IS DISTINCT FROM NEW.to_user_id
       )
    THEN

        UPDATE userProfile
        SET popularity = calculate_user_popularity(OLD.to_user_id)
        WHERE user_id = OLD.to_user_id;

    END IF;

    IF TG_OP = 'DELETE' THEN
        RETURN OLD;
    END IF;

    RETURN NEW;

END;
$$ LANGUAGE plpgsql;


--------------------------------------------------
-- TRIGGER
--------------------------------------------------

DROP TRIGGER IF EXISTS trg_update_user_popularity
ON interactions;

CREATE TRIGGER trg_update_user_popularity
AFTER INSERT OR UPDATE OR DELETE
ON interactions
FOR EACH ROW
EXECUTE FUNCTION update_user_popularity();


CREATE OR REPLACE FUNCTION check_max_pictures()
RETURNS TRIGGER AS $$
DECLARE
    picture_count INTEGER;
BEGIN
    -- Verrouille l'utilisateur pour éviter les insertions concurrentes
    PERFORM 1
    FROM users
    WHERE id = NEW.user_id
    FOR UPDATE;

    SELECT COUNT(*)
    INTO picture_count
    FROM pictures
    WHERE user_id = NEW.user_id;

    IF picture_count >= 5 THEN
        RAISE EXCEPTION 'Maximum de 5 photos autorisées par utilisateur'
            USING
                ERRCODE = '23514',
                CONSTRAINT = 'max_pictures';
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER max_pictures
BEFORE INSERT ON pictures
FOR EACH ROW
EXECUTE FUNCTION check_max_pictures();