-- Append-only protection for PoC aggregate parent records.
-- This is isolated experimental integrity evidence, not production qualification.

CREATE FUNCTION reject_immutable_aggregate_mutation()
RETURNS trigger
LANGUAGE plpgsql
AS $function$
BEGIN
    RAISE EXCEPTION '% is append-only; % is forbidden', TG_TABLE_NAME, TG_OP
        USING ERRCODE = '55000';
END;
$function$;

CREATE TRIGGER evidence_records_append_only
    BEFORE UPDATE OR DELETE ON evidence_records
    FOR EACH ROW EXECUTE FUNCTION reject_immutable_aggregate_mutation();

CREATE TRIGGER analyses_append_only
    BEFORE UPDATE OR DELETE ON analyses
    FOR EACH ROW EXECUTE FUNCTION reject_immutable_aggregate_mutation();

CREATE TRIGGER reports_append_only
    BEFORE UPDATE OR DELETE ON reports
    FOR EACH ROW EXECUTE FUNCTION reject_immutable_aggregate_mutation();
