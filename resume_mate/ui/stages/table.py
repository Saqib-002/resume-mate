from PySide6.QtWidgets import QTableWidget,QTableWidgetItem

class StageTable(QTableWidget):
    def __init__(self):
        super().__init__(0,6);self.setHorizontalHeaderLabels(["ID","Role","Company","Email","Job status","Draft versions"]);self.setSelectionBehavior(QTableWidget.SelectRows);self.setEditTriggers(QTableWidget.NoEditTriggers)
    def show_jobs(self,jobs):
        self.setRowCount(len(jobs))
        for row,job in enumerate(jobs):
            for col,value in enumerate([job.id,job.role,job.company,job.email,job.job_status,len(job.drafts)]):self.setItem(row,col,QTableWidgetItem(str(value)))
            status_item=self.item(row,4)
            if status_item:status_item.setToolTip(job.job_status)
        self.resizeColumnsToContents()
