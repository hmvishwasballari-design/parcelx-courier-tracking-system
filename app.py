"""ParcelX: standalone courier booking and tracking application."""
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog
import sqlite3, re, math, csv, uuid
from pathlib import Path
from datetime import datetime
DB = Path(__file__).with_name('parcelx.db')
FIELDS = ('sender_name','sender_city','receiver_name','receiver_city','receiver_pin','weight','service_type')
STATUSES = ('Booked','Dispatched','In Transit','Out for Delivery','Delivered','Cancelled')
def now(): return datetime.now().isoformat(sep=' ', timespec='seconds')
class Store:
    def __init__(self, path=DB):
        self.db=sqlite3.connect(path); self.db.row_factory=sqlite3.Row
        self.db.execute('PRAGMA foreign_keys=ON')
        self.db.executescript('''CREATE TABLE IF NOT EXISTS hubs(hub_id INTEGER PRIMARY KEY, city TEXT NOT NULL, pin_code TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS consignments(tracking_no TEXT PRIMARY KEY,sender_name TEXT NOT NULL,sender_city TEXT NOT NULL,receiver_name TEXT NOT NULL,receiver_city TEXT NOT NULL,receiver_pin TEXT NOT NULL,weight REAL NOT NULL,service_type TEXT NOT NULL,cost REAL NOT NULL,current_status TEXT NOT NULL,booking_date TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS tracking_history(hist_id INTEGER PRIMARY KEY,tracking_no TEXT NOT NULL REFERENCES consignments(tracking_no) ON DELETE CASCADE,status TEXT NOT NULL,location TEXT NOT NULL,timestamp TEXT NOT NULL);''')
    @staticmethod
    def validate(values):
        v=[str(x).strip() for x in values]
        if any(not x for x in v): raise ValueError('All fields are required.')
        if any(len(x)>100 for x in v[:4]): raise ValueError('Names and cities must be at most 100 characters.')
        if not re.fullmatch(r'[1-9][0-9]{5}',v[4]): raise ValueError('Enter a valid six-digit Indian PIN.')
        w=float(v[5]); service=v[6]
        if not math.isfinite(w) or not 0<w<=100: raise ValueError('Weight must be above 0 and at most 100 kg.')
        if service not in ('Standard','Express'): raise ValueError('Select a valid service.')
        return (*v[:5],w,service,round(50+w*(80 if service=='Express' else 40),2))
    def book(self, values):
        v=self.validate(values); key='PX-'+uuid.uuid4().hex[:10].upper()
        with self.db:
            self.db.execute('INSERT INTO consignments VALUES (?,?,?,?,?,?,?,?,?,?,?)',(key,*v,'Booked',now()))
            self.db.execute('INSERT INTO tracking_history(tracking_no,status,location,timestamp) VALUES (?,?,?,?)',(key,'Booked',v[1],now()))
        return key
    def edit(self,key,values):
        v=self.validate(values)
        with self.db: self.db.execute('UPDATE consignments SET sender_name=?,sender_city=?,receiver_name=?,receiver_city=?,receiver_pin=?,weight=?,service_type=?,cost=? WHERE tracking_no=?',(*v,key))
    def status(self,key,status,location):
        if status not in STATUSES or not location.strip(): raise ValueError('Select status and enter location.')
        with self.db:
            self.db.execute('UPDATE consignments SET current_status=? WHERE tracking_no=?',(status,key))
            self.db.execute('INSERT INTO tracking_history(tracking_no,status,location,timestamp) VALUES (?,?,?,?)',(key,status,location.strip(),now()))
    def delete(self,key):
        with self.db: self.db.execute('DELETE FROM consignments WHERE tracking_no=?',(key,))
    def rows(self,query=''):
        q='%'+query+'%'; return self.db.execute('SELECT * FROM consignments WHERE tracking_no LIKE ? OR sender_name LIKE ? OR receiver_name LIKE ? OR receiver_city LIKE ? ORDER BY booking_date DESC',(q,q,q,q)).fetchall()
    def history(self,key): return self.db.execute('SELECT status,location,timestamp FROM tracking_history WHERE tracking_no=? ORDER BY hist_id DESC',(key,)).fetchall()
    def hub(self,city,pin,key=None):
        if not city.strip() or not re.fullmatch(r'[1-9][0-9]{5}',pin): raise ValueError('Enter city and valid six-digit PIN.')
        with self.db:
            if key is None: self.db.execute('INSERT INTO hubs(city,pin_code) VALUES (?,?)',(city.strip(),pin))
            else: self.db.execute('UPDATE hubs SET city=?,pin_code=? WHERE hub_id=?',(city.strip(),pin,key))
    def hubs(self): return self.db.execute('SELECT * FROM hubs ORDER BY city').fetchall()
    def remove_hub(self,key):
        with self.db: self.db.execute('DELETE FROM hubs WHERE hub_id=?',(key,))
class App(tk.Tk):
    def __init__(self,store=None):
        super().__init__(); self.store=store or Store(); self.title('ParcelX | Courier Operations'); self.geometry('1200x850'); self.minsize(950,760); self.configure(bg='#101722')
        s=ttk.Style(self); s.theme_use('clam'); s.configure('.',font=('Segoe UI',10),background='#182332',foreground='#e8edf5'); s.configure('TFrame',background='#101722'); s.configure('TLabel',background='#101722'); s.configure('TButton',padding=8); s.configure('Accent.TButton',background='#eab84d',foreground='#101722'); s.map('Accent.TButton',background=[('active','#f5d17a')]); s.configure('Treeview',background='#182332',fieldbackground='#182332',foreground='#e8edf5',rowheight=30); s.configure('Treeview.Heading',background='#26364a',foreground='#ffffff'); s.map('Treeview',background=[('selected','#365b85')]); s.configure('TNotebook.Tab',background='#26364a',foreground='#ffffff',padding=(12,7)); s.map('TNotebook.Tab',background=[('selected','#365b85')]); s.configure('TEntry',fieldbackground='#ffffff',foreground='#101722'); s.configure('TCombobox',fieldbackground='#ffffff',foreground='#101722'); s.configure('TSpinbox',fieldbackground='#ffffff',foreground='#101722'); s.map('TCombobox',fieldbackground=[('readonly','#ffffff')],foreground=[('readonly','#101722')]);
        header=ttk.Frame(self,padding=20); header.pack(fill='x'); ttk.Label(header,text='ParcelX',font=('Segoe UI',27,'bold'),foreground='#eab84d').pack(side='left'); ttk.Label(header,text='COURIER OPERATIONS  /  LOCAL WORKSPACE').pack(side='right'); self.metrics=ttk.Label(self,font=('Segoe UI',14,'bold'),padding=15); self.metrics.pack(fill='x'); self.tabs=ttk.Notebook(self); self.tabs.pack(fill='both',expand=True,padx=20,pady=(0,15)); self.main=ttk.Frame(self.tabs,padding=14); self.hubtab=ttk.Frame(self.tabs,padding=14); self.tabs.add(self.main,text='Consignments & tracking'); self.tabs.add(self.hubtab,text='Hub management'); self.build_main(); self.build_hubs(); self.refresh(); self.refresh_hubs(); self.protocol('WM_DELETE_WINDOW',self.close)
    def close(self): self.store.db.close(); self.destroy()
    def button(self,parent,text,fn,accent=False): return ttk.Button(parent,text=text,command=lambda:self.safe(fn),style='Accent.TButton' if accent else 'TButton')
    def safe(self,fn):
        try: fn()
        except (ValueError,sqlite3.Error,OSError) as e: messagebox.showerror('ParcelX',str(e),parent=self)
    def table(self,parent,cols,widths):
        frame=ttk.Frame(parent); frame.pack(fill='both',expand=True,pady=5); t=ttk.Treeview(frame,columns=cols,show='headings',selectmode='browse',height=3 if cols[0]=='tracking_no' else 3 if cols[0]=='status' else 8); y=ttk.Scrollbar(frame,orient='vertical',command=t.yview); x=ttk.Scrollbar(frame,orient='horizontal',command=t.xview); t.configure(yscrollcommand=y.set,xscrollcommand=x.set); t.grid(row=0,column=0,sticky='nsew'); y.grid(row=0,column=1,sticky='ns'); x.grid(row=1,column=0,sticky='ew'); frame.rowconfigure(0,weight=1); frame.columnconfigure(0,weight=1)
        for c,w in zip(cols,widths): t.heading(c,text=c.replace('_',' ').title()); t.column(c,width=w,minwidth=70)
        return t
    def build_main(self):
        form=ttk.Frame(self.main); form.pack(fill='x'); self.vars=[tk.StringVar(value='1' if i==5 else 'Standard' if i==6 else '') for i in range(7)]
        for i,(field,var) in enumerate(zip(FIELDS,self.vars)):
            r,c=divmod(i,4); ttk.Label(form,text=field.replace('_',' ').title()).grid(row=r*2,column=c,sticky='w',padx=5); widget=ttk.Spinbox(form,from_=0.1,to=100,increment=.5,textvariable=var) if i==5 else ttk.Combobox(form,textvariable=var,values=('Standard','Express'),state='readonly') if i==6 else ttk.Entry(form,textvariable=var); widget.grid(row=r*2+1,column=c,sticky='ew',padx=5,pady=(3,8)); form.columnconfigure(c,weight=1)
        actions=ttk.Frame(self.main); actions.pack(fill='x');
        for label,fn in [('Book Parcel',self.book),('Save edits',self.edit),('Clear form',self.clear),('Delete parcel',self.delete),('Export CSV',self.export)]: self.button(actions,label,fn,label=='Book Parcel').pack(side='left',padx=3)
        search=ttk.Frame(self.main); search.pack(fill='x',pady=8); ttk.Label(search,text='Search consignments').pack(side='left'); self.query=tk.StringVar(); ttk.Entry(search,textvariable=self.query).pack(side='left',fill='x',expand=True,padx=8); self.query.trace_add('write',lambda *_:self.refresh()); self.tree=self.table(self.main,('tracking_no','sender_name','receiver_name','receiver_city','weight','service_type','cost','current_status'),(145,120,120,110,70,90,80,130)); self.tree.bind('<<TreeviewSelect>>',self.select)
        status=ttk.Frame(self.main); status.pack(fill='x',pady=5); self.statusvar=tk.StringVar(value='In Transit'); self.location=tk.StringVar(); ttk.Label(status,text='Status').pack(side='left'); ttk.Combobox(status,values=STATUSES,textvariable=self.statusvar,state='readonly',width=17).pack(side='left',padx=6); ttk.Label(status,text='Location').pack(side='left'); ttk.Entry(status,textvariable=self.location).pack(side='left',fill='x',expand=True,padx=6); self.button(status,'Update Status',self.update_status,True).pack(side='left'); ttk.Label(self.main,text='TRACKING HISTORY  /  Selected consignment',font=('Segoe UI',11,'bold')).pack(anchor='w'); self.hist=self.table(self.main,('status','location','timestamp'),(180,240,240))
    def values(self): return [v.get() for v in self.vars]
    def key(self):
        if not self.tree.selection(): raise ValueError('Select a consignment first.')
        return self.tree.selection()[0]
    def clear(self):
        for i,v in enumerate(self.vars): v.set('1' if i==5 else 'Standard' if i==6 else '')
        self.tree.selection_remove(*self.tree.selection()); self.hist.delete(*self.hist.get_children())
    def book(self):
        key=self.store.book(self.values()); self.query.set(''); self.refresh(key); messagebox.showinfo('Booked',f'Parcel booked: {key}',parent=self)
    def edit(self):
        key=self.key(); self.store.edit(key,self.values()); self.refresh(key); messagebox.showinfo('Saved','Consignment updated.',parent=self)
    def delete(self):
        key=self.key()
        if messagebox.askyesno('Confirm deletion','Delete parcel and its tracking history?',parent=self): self.store.delete(key); self.clear(); self.refresh()
    def update_status(self):
        key=self.key(); self.store.status(key,self.statusvar.get(),self.location.get()); self.refresh(key); messagebox.showinfo('Updated','Tracking event recorded.',parent=self)
    def refresh(self,key=None):
        self.tree.delete(*self.tree.get_children()); self.hist.delete(*self.hist.get_children()); rows=self.store.rows(self.query.get()); allrows=self.store.rows(); self.metrics.config(text=f'  TOTAL  {len(allrows)}      |      ACTIVE  {sum(r["current_status"] not in ("Delivered","Cancelled") for r in allrows)}      |      DELIVERED  {sum(r["current_status"]=="Delivered" for r in allrows)}')
        for r in rows: self.tree.insert('','end',iid=r['tracking_no'],values=[r[c] for c in self.tree['columns']])
        if key and self.tree.exists(key): self.tree.selection_set(key); self.tree.see(key); self.select()
    def select(self,event=None):
        if not self.tree.selection(): return
        key=self.key(); r=self.store.db.execute('SELECT * FROM consignments WHERE tracking_no=?',(key,)).fetchone()
        if not r: return
        for v,c in zip(self.vars,FIELDS): v.set(r[c])
        self.hist.delete(*self.hist.get_children())
        for h in self.store.history(key): self.hist.insert('','end',values=tuple(h))
    def export(self):
        path=filedialog.asksaveasfilename(defaultextension='.csv',filetypes=[('CSV','*.csv')]); rows=self.store.rows(self.query.get())
        if path:
            with open(path,'w',newline='',encoding='utf-8-sig') as f:
                w=csv.writer(f); w.writerow(('tracking_no',*FIELDS,'cost','current_status','booking_date')); w.writerows(tuple(r) for r in rows)
            messagebox.showinfo('Export','CSV saved.',parent=self)
    def build_hubs(self):
        f=ttk.Frame(self.hubtab); f.pack(fill='x'); self.city=tk.StringVar(); self.pin=tk.StringVar(); ttk.Label(f,text='City').pack(side='left'); ttk.Entry(f,textvariable=self.city).pack(side='left',padx=8); ttk.Label(f,text='PIN code').pack(side='left'); ttk.Entry(f,textvariable=self.pin).pack(side='left',padx=8)
        for label,fn in [('Add hub',lambda:self.save_hub(False)),('Save edits',lambda:self.save_hub(True)),('Delete hub',self.delete_hub)]: self.button(f,label,fn,label=='Add hub').pack(side='left',padx=3)
        self.ht=self.table(self.hubtab,('hub_id','city','pin_code'),(100,300,150)); self.ht.bind('<<TreeviewSelect>>',self.select_hub)
    def select_hub(self,e=None):
        if self.ht.selection(): _,city,pin=self.ht.item(self.ht.selection()[0],'values'); self.city.set(city); self.pin.set(pin)
    def hubkey(self):
        if not self.ht.selection(): raise ValueError('Select a hub first.')
        return int(self.ht.selection()[0])
    def save_hub(self,edit): self.store.hub(self.city.get(),self.pin.get(),self.hubkey() if edit else None); self.refresh_hubs()
    def delete_hub(self):
        key=self.hubkey()
        if messagebox.askyesno('Delete hub','Delete selected hub?',parent=self): self.store.remove_hub(key); self.refresh_hubs()
    def refresh_hubs(self):
        self.ht.delete(*self.ht.get_children())
        for r in self.store.hubs(): self.ht.insert('','end',iid=str(r['hub_id']),values=tuple(r))
if __name__=='__main__': App().mainloop()
