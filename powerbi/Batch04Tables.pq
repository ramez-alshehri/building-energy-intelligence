let
    // Create Batch04Folder as a required Text parameter pointing to the local export folder.
    ReadTyped = (name as text, types as list) as table =>
        let
            base = Text.TrimEnd(Batch04Folder, {Character.FromNumber(92), "/"}),
            input = Csv.Document(File.Contents(base & "/" & name & ".csv"),
                [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
            headers = Table.PromoteHeaders(input, [PromoteAllScalars = true]),
            fields = List.Transform(types, each _{0}),
            selected = Table.SelectColumns(headers, fields, MissingField.Error),
            nullable = Table.ReplaceValue(selected, "", null, Replacer.ReplaceValue, fields),
            typed = Table.TransformColumnTypes(nullable, types, "en-US")
        in typed,
    Building = ReadTyped("building", {{"building_id", type text}, {"site_id", type text},
        {"primary_use", type text}, {"reported_floor_area_sqm", type number}}),
    Calendar = ReadTyped("date", {{"date_key", Int64.Type}, {"date", type date}, {"year", Int64.Type},
        {"month_number", Int64.Type}, {"month", type text}, {"weekday_number", Int64.Type},
        {"weekday", type text}, {"month_start", type date}}),
    Hour = ReadTyped("hour", {{"hour_key", Int64.Type}, {"nominal_hour_label", type text}}),
    ObservationHour = ReadTyped("observation_hour",
        {{"building_id", type text}, {"nominal_timestamp", type text}, {"date_key", Int64.Type},
         {"hour_key", Int64.Type}, {"partition", type text}, {"dst_status", type text},
         {"electricity_kwh", type number}, {"cooling_thermal_kwh", type number}, {"air_temperature_c", type number},
         {"expected_electricity_kwh", type number}, {"residual_kwh", type number}, {"evaluable", Int64.Type},
         {"flagged", Int64.Type}, {"flag_sign", type text}, {"potential_excess_kwh", type number}}),
    EpisodeInput = ReadTyped("episode",
        {{"partition", type text}, {"building_id", type text}, {"start_nominal", type text},
         {"end_nominal", type text}, {"start_date_key", Int64.Type}, {"start_hour_key", Int64.Type},
         {"sign", type text}, {"hours", Int64.Type}, {"potential_excess_kwh", type number},
         {"frozen_priority_in_partition", Int64.Type}}),
    Episode = Table.AddColumn(EpisodeInput, "episode_key",
        each [partition] & "|" & [building_id] & "|" & [start_nominal], type text),
    Tariff = ReadTyped("tariff", {{"scenario", type text}, {"currency", type text},
        {"usd_per_kwh", type number}, {"assumption", type text}}),
    ModelMetrics = ReadTyped("model_metrics", {{"partition", type text}, {"population", type text},
        {"model_id", type text}, {"rows", Int64.Type}, {"mae_kwh", type number}, {"rmse_kwh", type number},
        {"wape_percent", type number}, {"nominal_building_hours", Int64.Type}, {"coverage_fraction", type number}}),
    ModelErrorTail = ReadTyped("model_error_tail", {{"partition", type text}, {"population", type text},
        {"model_id", type text}, {"max_absolute_error_kwh", type number},
        {"top_1pct_squared_error_share", type number}, {"leading_building_squared_error_share", type number}})
in
    [Building=Building, Calendar=Calendar, Hour=Hour, ObservationHour=ObservationHour,
     Episode=Episode, Tariff=Tariff, ModelMetrics=ModelMetrics, ModelErrorTail=ModelErrorTail]
