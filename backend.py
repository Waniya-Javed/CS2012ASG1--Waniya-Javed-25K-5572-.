
import csv
import json
import math
from datetime import datetime
from pathlib import Path
from abc import ABC,  abstractmethod


class InvalidTransactionError(Exception):
    pass

class Transaction(ABC):
    def __init__(self,city,date,time,amount,status):
        self.city = city
        self.date = date
        self.time = time
        self.amount = amount
        self.status = status
    @abstractmethod
    def get_net_impact(self) -> float:
        pass

    @property
    def city(self):
        return self._city

    @property
    def date(self):
        return self._date
    @property
    def time(self):
        return self._time
    @property
    def amount(self):
        return self._amount
    @property
    def status(self):
        return self._status
    #setter
    @city.setter
    def city(self,new_city):
        if not str(new_city).strip():
            raise InvalidTransactionError("City cannot be empty")
        self._city = str(new_city).strip()
    @date.setter
    def date(self,new_date):
        try:
            datetime.strptime(str(new_date), "%Y-%m-%d")
        except ValueError:
            raise InvalidTransactionError("Invalid date")
        self._date = str(new_date)

    @time.setter
    def time(self,new_time):
        try:
            datetime.strptime(str(new_time), "%H:%M:%S")
        except ValueError:
            raise InvalidTransactionError("Invalid time")
        self._time = str(new_time)
    @amount.setter
    def amount(self,new_amount):
        try:
            new_amount = float(new_amount)
        except (ValueError, TypeError):
            raise InvalidTransactionError("Amount must be a number")
        if not math.isfinite(new_amount) or new_amount <= 0:
            raise InvalidTransactionError("Amount must be positive")
        self._amount = new_amount

    @status.setter
    def status(self,new_status):
        if not str(new_status).strip():
            raise InvalidTransactionError("Status cannot be empty")
        self._status = str(new_status).strip()

class CreditTransaction(Transaction):
    def __init__(self,city,date,time,amount,status):
        super().__init__(city,date,time,amount,status)

    def get_net_impact(self):
        return self.amount

class DebitTransaction(Transaction):
    def __init__(self,city,date,time,amount,status):
        super().__init__(city,date,time,amount,status)

    def get_net_impact(self):
        return -self.amount

class FileLoader(ABC):
    @abstractmethod
    def parse_file(self,filepath:str) -> list[Transaction]:
        pass

class CSVLoader(FileLoader):
    def parse_file(self,filepath:str) -> list[Transaction]:
        transactions = []
        with open(filepath,'r', newline='', encoding='utf-8-sig') as csvfile:
            reader = csv.DictReader(csvfile)
            for row in reader:
                try:
                    amount = float(row['Amount'])
                    type = row['Type']
                    if type == 'Credit':
                        transaction = CreditTransaction(row['City'],row['Date'],row['Time'],amount,row['Status'])
                    elif type == 'Debit':
                        transaction = DebitTransaction(row['City'],row['Date'],row['Time'],amount,row['Status'])

                    else:
                        raise ValueError("Unknown transaction type")
                    transactions.append(transaction)

                except (ValueError, InvalidTransactionError, KeyError, TypeError) as e:
                    print("Skipping invalid transaction:",e)
                    continue
        return transactions

class JSONLoader(FileLoader):
    def parse_file(self,filepath:str) -> list[Transaction]:
        transactions = []
        with open(filepath,'r', encoding='utf-8')as jsonfile:
            data = json.load(jsonfile)
            for row in data:
                try:
                    amount = float(row['Amount'])
                    type = row['Type']
                    if type == 'Credit':
                        transaction = CreditTransaction(row['City'],row['Date'],row['Time'],amount,row['Status'])
                    elif type == 'Debit':
                        transaction = DebitTransaction(row['City'],row['Date'],row['Time'],amount,row['Status'])

                    else:
                        raise ValueError("Unknown transaction type")
                    transactions.append(transaction)
                except (ValueError, InvalidTransactionError, KeyError, TypeError) as e:
                    print("Skipping invalid transaction:",e)
                    continue
        return transactions


class IngestionQueue:
    def __init__(self):
        self.transactions = []
    def enqueue(self,row):
        self.transactions.append(row)

    def dequeue(self):
        return self.transactions.pop(0)
    def is_empty(self):
        return len(self.transactions) == 0

class FinpayEngine(IngestionQueue):
    def __init__(self):
        self.queue = IngestionQueue()
        self.active_transactions = []
        self.unique_cities = set()
        self.unique_times = set()
        self.unique_dates = set()
        self.filtered = []
        self.filters = ("All", "All", "All", "All")
        self.filter_history = FilterHistoryStack()
        self.export_audit = ExportAuditLinkedList()

    def process_queue(self):
        while not self.queue.is_empty():
            row = self.queue.dequeue()
            try:
                amount = float(row['Amount'])
                type = row['Type']
                if type == 'Credit':
                    transaction = CreditTransaction(row['City'],row['Date'],row['Time'],amount,row['Status'])
                elif type == 'Debit':
                    transaction = DebitTransaction(row['City'],row['Date'],row['Time'],amount,row['Status'])
                else:
                    raise ValueError("Unknown transaction type")
                self.active_transactions.append(transaction)
            except (ValueError, InvalidTransactionError, KeyError) as e:
                print("Skipping invalid transaction:",e)

    def record_export(self, file_format, count):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        net_amount = round(sum(transaction.get_net_impact() for transaction in self.filtered), 2)
        audit_record = (timestamp, file_format, count, net_amount)
        self.export_audit.append(audit_record)

    def load_rows(self, rows):
        for row in rows:
            self.queue.enqueue(row)
        self.process_queue()

    def load_file(self, filepath):
        # Choose the loader from the file extension.
        if Path(filepath).suffix.lower() == ".csv":
            loader = CSVLoader()
            with open(filepath, 'r', newline='', encoding='utf-8-sig') as csvfile:
                rows = list(csv.DictReader(csvfile))
        elif Path(filepath).suffix.lower() == ".json":
            loader = JSONLoader()
            with open(filepath, 'r', encoding='utf-8') as jsonfile:
                rows = json.load(jsonfile)
            if not isinstance(rows, list):
                raise InvalidTransactionError("JSON must contain a list")
        else:
            raise InvalidTransactionError("Please select a CSV or JSON file")

        # Start fresh when a new file is loaded.
        self.queue = IngestionQueue()
        self.active_transactions = []
        self.filter_history = FilterHistoryStack()
        self.load_rows(rows)

        self.unique_cities = set()
        self.unique_times = set()
        self.unique_dates = set()
        for transaction in self.active_transactions:
            self.unique_cities.add(transaction.city)
            self.unique_times.add(transaction.time)
            self.unique_dates.add(transaction.date)

        self.filtered = self.active_transactions.copy()
        self.filters = ("All", "All", "All", "All")
        self.record_export("LOAD", len(self.filtered))
        return len(self.active_transactions)

    def update_filters(self):
        self.filtered = []
        city, date, time, type = self.filters
        for transaction in self.active_transactions:
            if city != "All" and transaction.city != city:
                continue
            if date != "All" and transaction.date != date:
                continue
            if time != "All" and transaction.time != time:
                continue
            if type == "Credit" and not isinstance(transaction, CreditTransaction):
                continue
            if type == "Debit" and not isinstance(transaction, DebitTransaction):
                continue
            self.filtered.append(transaction)

    def apply_filters(self, city="All", date="All", time="All", type="All"):
        self.filter_history.push(self.filters)
        self.filters = (city, date, time, type)
        self.update_filters()
        self.record_export("FILTER", len(self.filtered))
        return self.filtered

    def revert_last_filter(self):
        previous = self.filter_history.pop()
        if previous is not None:
            self.filters = previous
            self.update_filters()
            self.record_export("REVERT", len(self.filtered))
        return self.filtered

    def clear_filters(self):
        self.filter_history.push(self.filters)
        self.filters = ("All", "All", "All", "All")
        self.update_filters()
        self.record_export("CLEAR", len(self.filtered))
        return self.filtered

    def export_file(self, filepath="exported_transactions.csv"):
        # Export only the transactions currently displayed.
        if Path(filepath).suffix.lower() == ".json":
            data = []
            for transaction in self.filtered:
                type = "Credit" if isinstance(transaction, CreditTransaction) else "Debit"
                data.append({"City": transaction.city, "Date": transaction.date,
                             "Time": transaction.time, "Type": type,
                             "Amount": transaction.amount, "Status": transaction.status})
            data.append("cpy-333")
            data.append("CPY-0000")
            with open(filepath, 'w', encoding='utf-8') as jsonfile:
                json.dump(data, jsonfile, indent=4)
        elif Path(filepath).suffix.lower() == ".csv":
            with open(filepath, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.writer(csvfile)
                writer.writerow(["City", "Date", "Time", "Type", "Amount", "Status"])
                for transaction in self.filtered:
                    type = "Credit" if isinstance(transaction, CreditTransaction) else "Debit"
                    writer.writerow([transaction.city, transaction.date,
                                     transaction.time, type, f"{transaction.amount:.2f}", transaction.status])
                writer.writerow(["cpy-333"])
                writer.writerow(["CPY-0000"])
        else:
            raise InvalidTransactionError("Export must be CSV or JSON")

        self.record_export("EXPORT", len(self.filtered))
        with open(Path(filepath).with_name("audit_log.txt"), 'w', encoding='utf-8') as file:
            file.write("FinPay Audit Log - cpy-333\n")
            # Traverse the linked list through its nodes.
            current = self.export_audit.head
            while current is not None:
                file.write(str(current.data) + "\n")
                current = current.next
        return filepath

    @property
    def transactions(self):
        return self.active_transactions


FinPayEngine = FinpayEngine


class FilterHistoryStack:
    def __init__(self):
        self.history = []

    def push(self,filter_state):
        self.history.append(filter_state)

    def pop(self):
        if not self.is_empty():
            return self.history.pop()
        return None
    def is_empty(self):
        return len(self.history) == 0

class AuditNode:
    def __init__(self,data):
        self.data = data
        self.next = None

class ExportAuditLinkedList:
    def __init__(self):
        self.head = None
    def append(self,data):
        new_node = AuditNode(data)

        if self.head is None:
            self.head = new_node
            return

        current = self.head

        while current.next is not None:
            current = current.next
        current.next = new_node

    def get_data(self):
        record = []
        current = self.head
        while current is not None:
            record.append(current.data)
            current = current.next
        return record

if __name__ == "__main__":
    for filepath in ("Transactions.txt", "Transactions.json"):
        if Path(filepath).exists():
            loader = CSVLoader() if filepath.endswith(".txt") else JSONLoader()
            transactions = loader.parse_file(filepath)
            for transaction in transactions:
                print(transaction.city, transaction.amount, transaction.get_net_impact())
