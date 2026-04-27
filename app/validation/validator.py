from datetime import datetime, timezone


class DataValidator:
    REQUIRED_FIELDS = ["period", "value", "source"]

    def validate_eia_data(self, records):
        if not records:
            return False, {"error": "No records received", "valid_count": 0}

        valid = []
        missing_fields = 0
        negative_prices = 0
        null_values = 0
        duplicates = 0
        seen = set()

        for record in records:
            skip = False

            for field in self.REQUIRED_FIELDS:
                if field not in record or record[field] is None:
                    missing_fields += 1
                    skip = True
                    break

            if skip:
                continue

            try:
                price = float(record["value"])
                if price < 0:
                    negative_prices += 1
                    skip = True
            except (ValueError, TypeError):
                null_values += 1
                skip = True

            if skip:
                continue

            country = record.get("area-name") or record.get("duoarea", "Unknown")
            product = record.get("product", "")
            period = record.get("period", "")
            unit = record.get("units", "")
            key = f"{country}_{product}_{period}_{unit}"

            if key in seen:
                duplicates += 1
                continue
            seen.add(key)
            valid.append(record)

        total = len(records)
        pass_rate = round(len(valid) / total * 100, 2) if total else 0

        report = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "total_input": total,
            "valid_count": len(valid),
            "pass_rate": pass_rate,
            "rejected": {
                "missing_fields": missing_fields,
                "negative_prices": negative_prices,
                "null_values": null_values,
                "duplicates": duplicates,
            },
        }

        print(f"✅ Validation: {len(valid)}/{total} records passed ({pass_rate}%)")
        if negative_prices:
            print(f"⚠️  {negative_prices} negative price records removed")
        if duplicates:
            print(f"⚠️  {duplicates} duplicate records removed")

        return len(valid) > 0, report
