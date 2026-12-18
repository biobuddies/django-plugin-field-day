SELECT
    "field_day_tests_place"."id",
    "field_day_tests_place"."latitude",
    "field_day_tests_place"."longitude",
    (
        12742017.6
        * ASIN(
            SQRT(
                (
                    POWER(
                        SIN(
                            (
                                (
                                    RADIANS(35.779591)
                                    - RADIANS(
                                        (CAST("field_day_tests_place"."latitude" AS real) / 1000000)
                                    )
                                )
                                / 2
                            )
                        ),
                        2
                    )
                    + (
                        (
                            COS(
                                RADIANS(
                                    (CAST("field_day_tests_place"."latitude" AS real) / 1000000)
                                )
                            )
                            * COS(RADIANS(35.779591))
                        )
                        * POWER(
                            SIN(
                                (
                                    (
                                        RADIANS(-78.638176)
                                        - RADIANS(
                                            (
                                                CAST("field_day_tests_place"."longitude" AS real)
                                                / 1000000
                                            )
                                        )
                                    )
                                    / 2
                                )
                            ),
                            2
                        )
                    )
                )
            )
        )
    ) AS "great_circle_meters",
    (
        6371008.8
        * (
            ABS(
                (
                    RADIANS(35.779591)
                    - RADIANS((CAST("field_day_tests_place"."latitude" AS real) / 1000000))
                )
            )
            + (
                MIN(
                    ABS(
                        (
                            RADIANS(-78.638176)
                            - RADIANS((CAST("field_day_tests_place"."longitude" AS real) / 1000000))
                        )
                    ),
                    (
                        (2 * PI())
                        - ABS(
                            (
                                RADIANS(-78.638176)
                                - RADIANS(
                                    (CAST("field_day_tests_place"."longitude" AS real) / 1000000)
                                )
                            )
                        )
                    )
                )
                * COS(
                    (
                        (
                            RADIANS((CAST("field_day_tests_place"."latitude" AS real) / 1000000))
                            + RADIANS(35.779591)
                        )
                        / 2
                    )
                )
            )
        )
    ) AS "manhattan_meters"
FROM "field_day_tests_place"
ORDER BY 4 ASC
