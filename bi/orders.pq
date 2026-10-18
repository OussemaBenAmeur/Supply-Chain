// Create a text parameter ReportFolder with an absolute path ending in a separator.
let
    Source = Csv.Document(File.Contents(ReportFolder & "orders.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyDates = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, {"actual_date", "processed_date"}),
    Typed = Table.TransformColumnTypes(EmptyDates, {{"id", Int64.Type}, {"customer_id", Int64.Type}, {"part_id", Int64.Type}, {"quantity", Int64.Type}, {"delivered_quantity", Int64.Type}, {"created_date", type date}, {"expected_date", type date}, {"actual_date", type date}, {"processed_date", type date}}),
    Valid = Table.SelectRows(Typed, each [quantity] > 0 and [expected_date] >= [created_date]),
    Unique = Table.Distinct(Valid, {"id"})
in
    Unique
