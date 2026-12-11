from sqlalchemy import Engine, inspect, text


def ensure_phase5_schema(engine: Engine) -> None:
    inspector = inspect(engine)
    tables = set(inspector.get_table_names())
    with engine.begin() as connection:
        if "courses" in tables:
            course_columns = {
                column["name"]
                for column in inspect(connection).get_columns("courses")
            }
            course_additions = {
                "detailed_description": "TEXT NOT NULL DEFAULT ''",
                "category": "VARCHAR(100) NOT NULL DEFAULT 'Professional Skills'",
                "difficulty": "VARCHAR(20) NOT NULL DEFAULT 'beginner'",
                "prerequisites": "TEXT NOT NULL DEFAULT '[]'",
                "learning_objectives": "TEXT NOT NULL DEFAULT '[]'",
                "skills": "TEXT NOT NULL DEFAULT '[]'",
                "completion_criteria": "TEXT NOT NULL DEFAULT '[]'",
            }
            for column_name, column_definition in course_additions.items():
                if column_name not in course_columns:
                    connection.execute(
                        text(
                            f"ALTER TABLE courses ADD COLUMN {column_name} "
                            f"{column_definition}"
                        )
                    )

        if "lessons" in tables:
            lesson_columns = {
                column["name"]
                for column in inspect(connection).get_columns("lessons")
            }
            if "course_module_id" not in lesson_columns:
                connection.execute(
                    text(
                        "ALTER TABLE lessons ADD COLUMN course_module_id INTEGER "
                        "REFERENCES course_modules(id) ON DELETE SET NULL"
                    )
                )

        if "topic_assessment_attempts" in tables:
            columns = {
                column["name"]
                for column in inspect(connection).get_columns("topic_assessment_attempts")
            }
            if "proficiency_classification" not in columns:
                connection.execute(
                    text(
                        "ALTER TABLE topic_assessment_attempts "
                        "ADD COLUMN proficiency_classification VARCHAR(30)"
                    )
                )
            if "adaptive_path_version" not in columns:
                connection.execute(
                    text(
                        "ALTER TABLE topic_assessment_attempts "
                        "ADD COLUMN adaptive_path_version INTEGER"
                    )
                )

        if "lesson_exercises" in tables:
            unique_constraints = inspect(connection).get_unique_constraints("lesson_exercises")
            unique_indexes = inspect(connection).get_indexes("lesson_exercises")
            has_unique_slug = any(
                constraint["column_names"] == ["slug"]
                for constraint in unique_constraints
            ) or any(
                index["unique"] and index["column_names"] == ["slug"]
                for index in unique_indexes
            )
            if not has_unique_slug:
                connection.execute(
                    text(
                        "CREATE UNIQUE INDEX IF NOT EXISTS "
                        "uq_lesson_exercises_slug ON lesson_exercises (slug)"
                    )
                )

        if "lessons" in tables:
            lesson_columns = {
                column["name"]
                for column in inspect(connection).get_columns("lessons")
            }
            if "course_module_id" not in lesson_columns:
                connection.execute(
                    text("ALTER TABLE lessons ADD COLUMN course_module_id INTEGER")
                )
