import datetime
import statistics
import functools
# 1.decorator for audit logging
def audit_logger(fun):
    @functools.wraps(fun) #fix: Preserves function metadata (__name__, __doc__)
    def wrapper(*args, **kwargs):
        print(f"[AUDIT] Running{fun.__name__} at {datetime.datetime.now()}")
        return fun(*args, **kwargs) # FIX 1: Returns the function result
    return wrapper # FIX 2: functools.wraps preserves original function metadata
# 2. OOP & data sturutures
class EnergySensor:
    def __init__(self,block_name,threshold_kwh):
        self.block_name = block_name
        self.threshold_kwh = threshold_kwh
        self.all_readings = [] # FIX 3: Instance attribute keeps readings separate for each sensor

    def ingest_data(self,raw_data):
        """
        raw data is a list of tuples :(hour_int,kwh_float)
        valid hours are 0-23, negative kwh values are sensor glitches.
        """
        for entry in raw_data:
            hour, kwh = entry# FIX 4: Correct tuple unpacking
            if hour < 0 or hour > 23 :
                continue # FIX 5: Skip invalid hour readings
            if kwh < 0:
                continue # FIX 6: Skip negative kwh readings
            self.all_readings.append(entry)
# 3. GENERATOR FOR MEMORY-EFFICIENT STREAMING
def spike_stream(readings,threshold):
    """
    should yeild tuples of(hour,kwh) where kwh exceeds threshold.
    """
    for hour, kwh in readings:
        if kwh > threshold:# FIX 7: Uses strictly greater than threshold
            yield (hour, kwh)# FIX 8: Uses yield to create a memory-efficient generator
# 4. open ended extension & execution
class CampusAuditReport(EnergySensor):
    def __init__(self, block_name, threshold_kwh,tariff_rate=8.5):
        super().__init__(block_name, threshold_kwh)# FIX 9: Calls parent constructor
        self.tariff_rate = tariff_rate

    @audit_logger
    def generate_summary(self):
        """
        calculates total kwh,estimated cost,spike events,
        peak consumption and mean hourly consumption.
        """
         # Calculate total valid kWh consumed
        total_kwh = sum(kwh for hour, kwh in self.all_readings)
        # calculate total estimated cost
        total_cost = total_kwh * self.tariff_rate
        # Count total spike events using generator
        spike_events = list(spike_stream(self.all_readings, self.threshold_kwh))
        spike_count = len(spike_events)# FIX 12: Corrected variable name

        # find peak kwh
        peak_kwh = max((kwh for hour, kwh in self.all_readings), default=0)
         # Calculate mean hourly consumption safely
        if self.all_readings:
            mean_consumption = statistics.mean(kwh for hour, kwh in self.all_readings)
        else:
            mean_consumption = 0
        # Return a summary dictionary
        return {
            "block_name": self.block_name,
            "total_kwh": total_kwh,
            "total_cost": total_cost,
            "spike_count": spike_count,
            "peak_kwh": peak_kwh,
            "mean_hourly_consumption": mean_consumption
        }
    # --- TEST HARNESS (Do not modify test inputs) ---
if __name__ == "__main__":

    cs_block = CampusAuditReport("computer science block", threshold_kwh=50.0, tariff_rate=9.0)
    admin_block = CampusAuditReport("admin block", threshold_kwh=30.0)
       
    cs_data = [(0, 42.5), (1, -15.0), (2, 55.0), (25, 60.0), (3, 50.0), (4, 72.0)]
    admin_data = [(0, 20.0), (1, 35.0)]
       
    cs_block.ingest_data(cs_data)
    admin_block.ingest_data(admin_data)
       
           # verify isolation of readings between instances
    assert len(cs_block.all_readings) == 4, f"expected 4 readings, got {len(cs_block.all_readings)}"
    assert len(admin_block.all_readings) == 2, f"expected 2 readings, got {len(admin_block.all_readings)}"
       
           # Verify generator behavior
    stream = spike_stream(cs_block.all_readings, cs_block.threshold_kwh)
    assert hasattr(stream, '__next__'), "spike_stream must be a generator!"
    assert list(stream) == [(2, 55.0), (4, 72.0)], "Incorrect spike filtering!"
       
           # Verify decorator metadata preservation & summary output
    assert cs_block.generate_summary.__name__ == "generate_summary", "Decorator broke function metadata!"
       
    report = cs_block.generate_summary()
       
    assert isinstance(report, dict) and report.get("total_kwh") == 219.5, "Summary calculation failed!"
       
    print("All assertions passed! Report:", report)
       