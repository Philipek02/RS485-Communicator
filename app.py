import tkinter as tk
from tkinter import ttk
import serial.tools.list_ports
import serial
from tkinter.scrolledtext import ScrolledText
from datetime import datetime


serial_port = None  # uchwyt do otwartego portu (do zamykania później)

# Odświeżanie listy portów
def refresh_ports():
    ports = serial.tools.list_ports.comports()
    combo_COM['values'] = [port.device for port in ports]
    if ports:
        combo_COM.current(0)  # pierwsza pozycja z comboboxa defaultowo
    else:
        combo_COM.set("COM not available")

# Otwieranie portu
def open_port():
    global serial_port
    if combo_COM.get() == "COM not available":
        conn_state_label.config(text="COM port not available", fg="black")
        return
    try:
        # Zamknij poprzedni port jeśli był otwarty
        if serial_port and serial_port.is_open:
            serial_port.close()

        serial_port = serial.Serial(
            port=combo_COM.get(),
            baudrate=int(combo_baudrate.get()),
            bytesize=8,
            timeout=2,
            stopbits=serial.STOPBITS_ONE
        )
        append_log(f"[INFO] Opened {combo_COM.get()} | Baudrate: {combo_baudrate.get()}", "sys")
        conn_state_label.config(text=f"Opened {combo_COM.get()}    |    Baudrate: {combo_baudrate.get()}", fg="darkgreen")
    except serial.SerialException as e:
        conn_state_label.config(text="Open failed", fg="red4")

def close_port():
    global serial_port
    if serial_port and serial_port.is_open:
        temp_port_name = serial_port.name
        serial_port.close()
        conn_state_label.config(text="COM closed", fg="black")
        append_log(f"[INFO] Closed {temp_port_name}", "sys")

    else:
        conn_state_label.config(text="COM not opened", fg="black")

def send_text(event=None):
    if serial_port and serial_port.is_open:
        if entry_msg.get() == "" or entry_msg.get() == " ":
            message_error_label.config(text="Message cannot be null or space", fg="red4")
            return
        text = entry_msg.get()
        serial_port.write((text + "\n").encode("utf-8"))  # wysyłka
        append_log(text, "tx") # dopisanie do logu
        entry_msg.delete(0, tk.END)  # wyczyść pole
        message_error_label.config(text="Message sent!", fg="darkgreen")
    else:
        conn_state_label.config(text="Configure the connection and open the COM port first", fg="red4")

def append_log(text: str, tag: str = "rx", with_time: bool = True):
    if with_time:
        ts = datetime.now().strftime("%H:%M:%S")  # HH:MM:SS.mmm
        line = f"[{ts}] {text}"
    else:
        line = text

    log.configure(state="normal")
    log.insert("end", line + "\n", tag)
    log.configure(state="disabled")
    log.see("end")

# FUNKCJA do cyklicznego odczytu portu:
def poll_serial():
    try:
        if serial_port and serial_port.is_open:
            waiting = serial_port.in_waiting
            if waiting:
                data = serial_port.read(waiting)
                text = data.decode("utf-8", errors="replace").rstrip("\r\n")
                if text:
                    append_log(text, "rx")
    except serial.SerialException as e:
        append_log(f"[Serial error] {e}", "err")
    finally:
        # odpal ponownie za 100 ms
        root.after(100, poll_serial)


# Glowne okno - ustawienia okna 
root = tk.Tk()
root.title("RS485 Sender")
root.geometry("700x400")
root.minsize(400,300)

# Górny panel wyboru comportu i ustawien połączenia
frame_top = tk.Frame(root)
frame_top.pack(pady=15)

tk.Label(frame_top, text="Port COM:").pack(side=tk.LEFT, padx=5)

combo_COM = ttk.Combobox(frame_top, state="readonly", width=20)
combo_COM.pack(side=tk.LEFT, padx=5)

btn_refresh = tk.Button(frame_top, text="Refresh", command=refresh_ports)
btn_refresh.pack(side=tk.LEFT, padx=5)

tk.Label(frame_top, text="Baud rate:").pack(side=tk.LEFT, padx=5)

baudrates = (9600, 19200, 38400, 57600, 115200)
combo_baudrate = ttk.Combobox(frame_top, state="readonly", values=baudrates, width=10)
combo_baudrate.current(0)
combo_baudrate.pack(side=tk.LEFT, padx=5)

# Panel z przyciskami
frame_below_top = tk.Frame(root)
frame_below_top.pack(pady=5)

open_port_button = tk.Button(frame_below_top, text="Open selected port", command=open_port)
open_port_button.pack(side=tk.LEFT, padx=10)

close_port_button = tk.Button(frame_below_top, text="Close opened port", command=close_port)
close_port_button.pack(side=tk.LEFT, padx=10)

# Etykiety statusu
conn_state_label = tk.Label(root, font=("Arial", 12, "bold"), text="COM not opened")
conn_state_label.pack(pady=5)

# --- Pole tekstowe i wysyłka ---
frame_msg = tk.Frame(root)
frame_msg.pack(pady=10, fill="x")

tk.Label(frame_msg, text="Message to send:").pack(side=tk.LEFT, padx=5)

msg_var = tk.StringVar()
entry_msg = ttk.Entry(frame_msg, textvariable=msg_var, width=40)
entry_msg.pack(side=tk.LEFT, padx=5, expand=True, fill="x")

btn_send = tk.Button(frame_msg, text="Send", command=send_text)
btn_send.pack(side=tk.LEFT, padx=5)

# Enter w polu = wyślij
entry_msg.bind("<Return>", send_text)

# label z blędem w przypadku gdy ktos chce wysłać puste pole
message_error_label = tk.Label(root, font=("Arial", 8, "bold"), text="")
message_error_label.pack(pady=5)

log = ScrolledText(root, height=12, state="disabled", wrap="none")
log.pack(padx=10, pady=8, fill="both", expand=True)

# (opcjonalnie proste kolory tagów)
log.tag_config("rx", foreground="black")    # odebrane
log.tag_config("tx", foreground="hot pink")   # wysłane
log.tag_config("err", foreground="red")    # błędy
log.tag_config("sys", foreground="navy")    # informacje systemowe takie jak otwarcie portu



# start
refresh_ports()
root.mainloop()
