import customtkinter as ctk
from tkinter import messagebox, filedialog
from tkinterdnd2 import DND_FILES
from typing import Callable, Optional
import os


class AdminWindow:
    """Fenêtre d'administration modernisée avec CustomTkinter"""
    
    def __init__(self, root: ctk.CTkToplevel, db, file_handler, on_changes: Callable):
        self.root = root
        self.db = db
        self.file_handler = file_handler
        self.on_changes = on_changes
        
        self.root.title("Administration - Gestion des Dossiers")
        self.root.geometry("1100x750")
        
        # Centrer la fenêtre
        self.center_window()
        
        # Créer l'interface
        self.create_widgets()
        
        # Charger les dossiers
        self.load_folders()
    
    def center_window(self):
        """Centrer la fenêtre"""
        self.root.update_idletasks()
        width = 1100
        height = 750
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')
    
    def create_widgets(self):
        """Créer les widgets"""
        # ============= EN-TÊTE =============
        header = ctk.CTkFrame(
            self.root,
            height=80,
            corner_radius=0,
            fg_color=("#1a1a1a", "#0d0d0d")
        )
        header.pack(fill="x")
        header.pack_propagate(False)
        
        # Titre
        title_label = ctk.CTkLabel(
            header,
            text="📁 Gestion des Dossiers",
            font=ctk.CTkFont(size=24, weight="bold"),
            text_color=("#ffffff", "#ffffff")
        )
        title_label.pack(side="left", padx=30, pady=20)
        
        # Bouton fermer
        close_button = ctk.CTkButton(
            header,
            text="✖️ Fermer",
            width=120,
            height=45,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color=("#dc3545", "#b02a37"),
            hover_color=("#e04555", "#c03545"),
            command=self.root.destroy
        )
        close_button.pack(side="right", padx=30)
        
        # ============= ZONE DRAG & DROP =============
        dragdrop_container = ctk.CTkFrame(
            self.root,
            fg_color="transparent"
        )
        dragdrop_container.pack(fill="x", padx=20, pady=20)
        
        dragdrop_frame = ctk.CTkFrame(
            dragdrop_container,
            height=160,
            corner_radius=15,
            fg_color=("#e7f3ff", "#1a3a52"),
            border_width=3,
            border_color=("#0066cc", "#0088ee")
        )
        dragdrop_frame.pack(fill="x")
        dragdrop_frame.pack_propagate(False)
        
        # Titre de la zone
        ctk.CTkLabel(
            dragdrop_frame,
            text="📦 Zone Drag & Drop - Import de Dossiers",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color=("#0066cc", "#00aaff")
        ).pack(pady=(15, 10))
        
        # Zone de drop
        self.drop_zone = ctk.CTkLabel(
            dragdrop_frame,
            text="⬇️ Glissez-déposez un dossier ici pour l'importer\n\n"
                 "✅ Tous les fichiers (.docx, .pdf, .xlsx) seront importés\n"
                 "✅ L'arborescence complète sera conservée",
            font=ctk.CTkFont(size=13),
            fg_color=("#ffffff", "#2a4a5a"),
            corner_radius=10,
            height=90,
            cursor="hand2"
        )
        self.drop_zone.pack(fill="x", padx=20, pady=(0, 15))
        
        # Configuration du drag & drop
        self.drop_zone.drop_target_register(DND_FILES)
        self.drop_zone.dnd_bind('<<Drop>>', self.on_drop)
        
        # Clic pour sélectionner
        self.drop_zone.bind('<Button-1>', lambda e: self.import_folder())
        
        # ============= BARRE D'OUTILS =============
        toolbar = ctk.CTkFrame(
            self.root,
            fg_color="transparent"
        )
        toolbar.pack(fill="x", padx=20, pady=(0, 15))
        
        # Boutons
        button_data = [
            ("➕ Nouveau Dossier", "#28a745", "#1e7e34", self.create_folder),
            ("📂 Importer Dossier", "#1f538d", "#14375e", self.import_folder),
            ("📄 Importer Fichiers", "#17a2b8", "#138496", self.import_files),
            ("🔄 Rafraîchir", "#6c757d", "#5a6268", self.load_folders)
        ]
        
        for text, fg_color, hover_color, command in button_data:
            btn = ctk.CTkButton(
                toolbar,
                text=text,
                width=160,
                height=45,
                font=ctk.CTkFont(size=13, weight="bold"),
                fg_color=fg_color,
                hover_color=hover_color,
                command=command
            )
            btn.pack(side="left", padx=5)
        
        # ============= LISTE DES DOSSIERS =============
        list_frame = ctk.CTkFrame(
            self.root,
            fg_color="transparent"
        )
        list_frame.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        
        # Scrollable frame pour les dossiers
        self.folders_list = ctk.CTkScrollableFrame(
            list_frame,
            fg_color=("#f0f0f0", "#2b2b2b"),
            corner_radius=15
        )
        self.folders_list.pack(fill="both", expand=True)
    
    def load_folders(self):
        """Charger les dossiers dans la liste"""
        # Nettoyer la liste
        for widget in self.folders_list.winfo_children():
            widget.destroy()
        
        # Charger les dossiers racine
        root_folders = self.db.get_subfolders(None)
        
        if not root_folders:
            ctk.CTkLabel(
                self.folders_list,
                text="📭 Aucun dossier\n\nCommencez par créer ou importer un dossier",
                font=ctk.CTkFont(size=16),
                text_color=("gray50", "gray60")
            ).pack(expand=True, pady=100)
            return
        
        for folder in root_folders:
            self.insert_folder_card(self.folders_list, folder, level=0)
    
    def insert_folder_card(self, parent, folder: dict, level: int):
        """Insérer une carte de dossier"""
        # Frame principale de la carte
        card = ctk.CTkFrame(
            parent,
            fg_color=("#ffffff", "#1e1e1e"),
            corner_radius=10,
            border_width=1,
            border_color=("gray80", "gray30")
        )
        card.pack(fill="x", padx=(level * 30 + 10, 10), pady=5)
        
        # Frame intérieur
        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="x", padx=15, pady=12)
        
        # Icône et info
        left_frame = ctk.CTkFrame(inner, fg_color="transparent")
        left_frame.pack(side="left", fill="both", expand=True)
        
        # Nom avec icône
        name_frame = ctk.CTkFrame(left_frame, fg_color="transparent")
        name_frame.pack(side="left")
        
        ctk.CTkLabel(
            name_frame,
            text="📁",
            font=ctk.CTkFont(size=24)
        ).pack(side="left", padx=(0, 10))
        
        info_frame = ctk.CTkFrame(name_frame, fg_color="transparent")
        info_frame.pack(side="left")
        
        ctk.CTkLabel(
            info_frame,
            text=folder['name'],
            font=ctk.CTkFont(size=15, weight="bold"),
            anchor="w"
        ).pack(anchor="w")
        
        file_count = self.db.count_files_in_folder(folder['id'], recursive=True)
        ctk.CTkLabel(
            info_frame,
            text=f"{file_count} fichier{'s' if file_count > 1 else ''} • ID: {folder['id']}",
            font=ctk.CTkFont(size=11),
            text_color=("gray50", "gray60"),
            anchor="w"
        ).pack(anchor="w")
        
        # Boutons d'action
        button_frame = ctk.CTkFrame(inner, fg_color="transparent")
        button_frame.pack(side="right")
        
        buttons_data = [
            ("➕", "#28a745", "#1e7e34", lambda f=folder: self.add_subfolder(f['id'])),
            ("✏️", "#ffc107", "#e0a800", lambda f=folder: self.rename_folder(f['id'])),
            ("📄", "#17a2b8", "#138496", lambda f=folder: self.manage_files(f['id'])),
            ("🗑️", "#dc3545", "#b02a37", lambda f=folder: self.delete_folder(f['id']))
        ]
        
        for text, fg_color, hover_color, command in buttons_data:
            ctk.CTkButton(
                button_frame,
                text=text,
                width=45,
                height=35,
                font=ctk.CTkFont(size=14, weight="bold"),
                fg_color=fg_color,
                hover_color=hover_color,
                command=command
            ).pack(side="left", padx=2)
        
        # Charger les sous-dossiers
        subfolders = self.db.get_subfolders(folder['id'])
        for subfolder in subfolders:
            self.insert_folder_card(parent, subfolder, level + 1)
    
    def on_drop(self, event):
        """Gérer le drop d'un dossier"""
        path = event.data
        
        if path.startswith('{') and path.endswith('}'):
            path = path[1:-1]
        
        path = path.strip()
        
        if not os.path.isdir(path):
            messagebox.showerror(
                "Erreur",
                "❌ Veuillez déposer un dossier, pas un fichier."
            )
            return
        
        folder_name = os.path.basename(path)
        response = messagebox.askyesno(
            "Confirmation",
            f"📁 Voulez-vous importer le dossier :\n\n{folder_name}\n\n"
            "✅ Tous les fichiers (.pdf, .docx, .xlsx)\n"
            "✅ L'arborescence complète",
            icon='question'
        )
        
        if response:
            self.import_folder_path(path)
    
    def import_folder_path(self, folder_path: str):
        """Importer un dossier depuis un chemin"""
        try:
            # Fenêtre de progression
            progress = ctk.CTkToplevel(self.root)
            progress.title("Importation en cours...")
            progress.geometry("600x280")
            progress.transient(self.root)
            progress.grab_set()
            
            # Centrer
            progress.update_idletasks()
            x = (progress.winfo_screenwidth() // 2) - 300
            y = (progress.winfo_screenheight() // 2) - 140
            progress.geometry(f'600x280+{x}+{y}')
            
            ctk.CTkLabel(
                progress,
                text="⏳ Importation en cours...",
                font=ctk.CTkFont(size=20, weight="bold"),
                text_color=("#1f538d", "#2563a8")
            ).pack(pady=30)
            
            ctk.CTkLabel(
                progress,
                text="📂 Analyse du dossier et importation des fichiers...\n\n"
                     "Cela peut prendre quelques instants.",
                font=ctk.CTkFont(size=14),
                text_color=("gray50", "gray60")
            ).pack(pady=10)
            
            ctk.CTkLabel(
                progress,
                text="✅ Tous les fichiers (.docx, .pdf, .xlsx)\n"
                     "✅ L'arborescence complète\n"
                     "✅ Les sous-dossiers automatiquement",
                font=ctk.CTkFont(size=12),
                text_color=("#28a745", "#4ade80")
            ).pack(pady=15)
            
            progress.update()
            
            # Importer
            print(f"\n{'='*70}")
            print(f"🚀 IMPORT: {folder_path}")
            print(f"{'='*70}")
            
            count = self.file_handler.save_files_from_folder(folder_path, self.db, None)
            
            print(f"{'='*70}")
            print(f"✅ FIN: {count} fichiers")
            print(f"{'='*70}\n")
            
            progress.destroy()
            
            if count > 0:
                messagebox.showinfo(
                    "Succès",
                    f"✅ Importation réussie !\n\n"
                    f"📊 {count} fichier(s) importé(s)\n"
                    f"📁 {os.path.basename(folder_path)}"
                )
            else:
                messagebox.showwarning(
                    "Attention",
                    f"⚠️ Aucun fichier importé\n\n"
                    f"Formats acceptés: PDF, Word, Excel"
                )
            
            self.load_folders()
            self.on_changes()
            
        except Exception as e:
            if 'progress' in locals():
                progress.destroy()
            messagebox.showerror("Erreur", f"❌ Impossible d'importer:\n\n{e}")
            import traceback
            traceback.print_exc()
    
    def create_folder(self):
        """Créer un nouveau dossier"""
        dialog = ctk.CTkInputDialog(
            text="Nom du dossier:",
            title="Nouveau Dossier"
        )
        name = dialog.get_input()
        
        if name and name.strip():
            try:
                self.db.create_folder(name.strip(), None)
                messagebox.showinfo("Succès", "✅ Dossier créé avec succès")
                self.load_folders()
                self.on_changes()
            except Exception as e:
                messagebox.showerror("Erreur", f"❌ Impossible de créer:\n{e}")
    
    def add_subfolder(self, parent_id: int):
        """Ajouter un sous-dossier"""
        dialog = ctk.CTkInputDialog(
            text="Nom du sous-dossier:",
            title="Nouveau Sous-Dossier"
        )
        name = dialog.get_input()
        
        if name and name.strip():
            try:
                self.db.create_folder(name.strip(), parent_id)
                messagebox.showinfo("Succès", "✅ Sous-dossier créé")
                self.load_folders()
                self.on_changes()
            except Exception as e:
                messagebox.showerror("Erreur", f"❌ Impossible de créer:\n{e}")
    
    def rename_folder(self, folder_id: int):
        """Renommer un dossier"""
        folder = self.db.get_folder(folder_id)
        if not folder:
            messagebox.showerror("Erreur", "❌ Dossier introuvable")
            return
        
        dialog = ctk.CTkInputDialog(
            text="Nouveau nom:",
            title="Renommer le Dossier"
        )
        dialog.get_input()  # Ouvrir le dialogue
        dialog._entry.delete(0, "end")
        dialog._entry.insert(0, folder['name'])
        
        new_name = dialog.get_input()
        
        if new_name and new_name.strip():
            try:
                self.db.update_folder(folder_id, new_name.strip())
                messagebox.showinfo("Succès", "✅ Dossier renommé")
                self.load_folders()
                self.on_changes()
            except Exception as e:
                messagebox.showerror("Erreur", f"❌ Impossible de renommer:\n{e}")
    
    def delete_folder(self, folder_id: int):
        """Supprimer un dossier"""
        folder = self.db.get_folder(folder_id)
        if not folder:
            messagebox.showerror("Erreur", "❌ Dossier introuvable")
            return
        
        response = messagebox.askyesno(
            "Confirmation",
            f"⚠️ Supprimer '{folder['name']}' ?\n\n"
            "Tous les fichiers et sous-dossiers seront supprimés.",
            icon='warning'
        )
        
        if response:
            try:
                self.db.delete_folder(folder_id)
                messagebox.showinfo("Succès", "✅ Dossier supprimé")
                self.load_folders()
                self.on_changes()
            except Exception as e:
                messagebox.showerror("Erreur", f"❌ Impossible de supprimer:\n{e}")
    
    def manage_files(self, folder_id: int):
        """Gérer les fichiers d'un dossier"""
        folder = self.db.get_folder(folder_id)
        if not folder:
            messagebox.showerror("Erreur", "❌ Dossier introuvable")
            return
        
        file_window = ctk.CTkToplevel(self.root)
        FileManagerWindow(file_window, self.db, self.file_handler, folder, self.on_changes)
    
    def import_folder(self):
        """Importer un dossier"""
        folder_path = filedialog.askdirectory(title="Sélectionner un dossier")
        
        if not folder_path:
            return
        
        response = messagebox.askyesno(
            "Confirmation",
            f"📁 Importer:\n\n{folder_path}\n\n"
            "✅ Tous les fichiers\n"
            "✅ Tous les sous-dossiers\n"
            "✅ Arborescence complète",
            icon='question'
        )
        
        if response:
            self.import_folder_path(folder_path)
    
    def import_files(self):
        """Importer des fichiers dans un dossier"""
        # Demander d'abord de sélectionner un dossier de destination
        folders = self.db.get_all_folders()
        
        if not folders:
            messagebox.showwarning(
                "Attention",
                "⚠️ Veuillez d'abord créer un dossier"
            )
            return
        
        # Créer une fenêtre de sélection de dossier
        selector = ctk.CTkToplevel(self.root)
        selector.title("Sélectionner un dossier")
        selector.geometry("400x500")
        selector.transient(self.root)
        selector.grab_set()
        
        # Centrer
        selector.update_idletasks()
        x = (selector.winfo_screenwidth() // 2) - 200
        y = (selector.winfo_screenheight() // 2) - 250
        selector.geometry(f'400x500+{x}+{y}')
        
        ctk.CTkLabel(
            selector,
            text="📁 Choisir le dossier de destination",
            font=ctk.CTkFont(size=16, weight="bold")
        ).pack(pady=20)
        
        selected_folder_id = [None]
        
        scroll_frame = ctk.CTkScrollableFrame(selector)
        scroll_frame.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        
        for folder in folders:
            btn = ctk.CTkButton(
                scroll_frame,
                text=f"📁 {folder['name']}",
                height=45,
                font=ctk.CTkFont(size=14),
                fg_color=("#1f538d", "#14375e"),
                hover_color=("#2563a8", "#1a4a7a"),
                command=lambda fid=folder['id']: [
                    selected_folder_id.__setitem__(0, fid),
                    selector.destroy()
                ]
            )
            btn.pack(fill="x", pady=5)
        
        selector.wait_window()
        
        if not selected_folder_id[0]:
            return
        
        # Sélectionner les fichiers
        file_paths = filedialog.askopenfilenames(
            title="Sélectionner des fichiers",
            filetypes=[
                ("Tous supportés", "*.pdf *.docx *.xlsx *.doc *.xls"),
                ("PDF", "*.pdf"),
                ("Word", "*.docx *.doc"),
                ("Excel", "*.xlsx *.xls"),
                ("Tous", "*.*")
            ]
        )
        
        if not file_paths:
            return
        
        try:
            success_count = 0
            error_count = 0
            
            for file_path in file_paths:
                filename = os.path.basename(file_path)
                
                if self.file_handler.is_allowed_file(filename):
                    folder = self.db.get_folder(selected_folder_id[0])
                    success, dest_path = self.file_handler.save_file(
                        file_path,
                        filename,
                        folder['name'] if folder else ""
                    )
                    
                    if success:
                        self.db.add_file(selected_folder_id[0], filename, dest_path)
                        success_count += 1
                    else:
                        error_count += 1
                else:
                    error_count += 1
            
            if error_count == 0:
                messagebox.showinfo(
                    "Succès",
                    f"✅ {success_count} fichier(s) importé(s)"
                )
            else:
                messagebox.showwarning(
                    "Attention",
                    f"✅ {success_count} importé(s)\n"
                    f"⚠️ {error_count} erreur(s)"
                )
            
            self.load_folders()
            self.on_changes()
            
        except Exception as e:
            messagebox.showerror("Erreur", f"❌ Impossible d'importer:\n{e}")


class FileManagerWindow:
    """Fenêtre de gestion des fichiers modernisée"""
    
    def __init__(self, root: ctk.CTkToplevel, db, file_handler, folder: dict, on_changes: Callable):
        self.root = root
        self.db = db
        self.file_handler = file_handler
        self.folder = folder
        self.on_changes = on_changes
        
        self.root.title(f"Fichiers - {folder['name']}")
        self.root.geometry("900x650")
        
        self.center_window()
        self.create_widgets()
        self.load_files()
    
    def center_window(self):
        """Centrer la fenêtre"""
        self.root.update_idletasks()
        width = 900
        height = 650
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')
    
    def create_widgets(self):
        """Créer les widgets"""
        # En-tête
        header = ctk.CTkFrame(
            self.root,
            height=80,
            corner_radius=0,
            fg_color=("#17a2b8", "#138496")
        )
        header.pack(fill="x")
        header.pack_propagate(False)
        
        ctk.CTkLabel(
            header,
            text=f"📄 Fichiers - {self.folder['name']}",
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color=("#ffffff", "#ffffff")
        ).pack(side="left", padx=30, pady=20)
        
        ctk.CTkButton(
            header,
            text="✖️ Fermer",
            width=120,
            height=45,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color=("#dc3545", "#b02a37"),
            hover_color=("#e04555", "#c03545"),
            command=self.root.destroy
        ).pack(side="right", padx=30)
        
        # Toolbar
        toolbar = ctk.CTkFrame(self.root, fg_color="transparent")
        toolbar.pack(fill="x", padx=20, pady=15)
        
        buttons = [
            ("➕ Ajouter", "#28a745", "#1e7e34", self.add_files),
            ("🗑️ Supprimer", "#dc3545", "#b02a37", self.delete_file),
            ("👁️ Ouvrir", "#1f538d", "#14375e", self.open_file),
            ("🔄 Rafraîchir", "#6c757d", "#5a6268", self.load_files)
        ]
        
        for text, fg_color, hover_color, command in buttons:
            ctk.CTkButton(
                toolbar,
                text=text,
                width=140,
                height=45,
                font=ctk.CTkFont(size=13, weight="bold"),
                fg_color=fg_color,
                hover_color=hover_color,
                command=command
            ).pack(side="left", padx=5)
        
        # Liste des fichiers
        self.files_list = ctk.CTkScrollableFrame(
            self.root,
            fg_color=("#f0f0f0", "#2b2b2b"),
            corner_radius=15
        )
        self.files_list.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        
        self.selected_file_id = None
    
    def load_files(self):
        """Charger les fichiers"""
        for widget in self.files_list.winfo_children():
            widget.destroy()
        
        files = self.db.get_files_in_folder(self.folder['id'])
        
        if not files:
            ctk.CTkLabel(
                self.files_list,
                text="📭 Aucun fichier\n\nAjoutez des fichiers avec le bouton ci-dessus",
                font=ctk.CTkFont(size=16),
                text_color=("gray50", "gray60")
            ).pack(expand=True, pady=100)
            return
        
        for file in files:
            self.create_file_card(file)
    
    def create_file_card(self, file: dict):
        """Créer une carte de fichier"""
        extension = file['filename'].rsplit('.', 1)[-1].lower() if '.' in file['filename'] else ''
        icon = self.file_handler.get_file_icon(extension)
        
        card = ctk.CTkFrame(
            self.files_list,
            height=70,
            fg_color=("#ffffff", "#1e1e1e"),
            corner_radius=10,
            border_width=1,
            border_color=("gray80", "gray30")
        )
        card.pack(fill="x", pady=5)
        card.pack_propagate(False)
        
        # Icône
        ctk.CTkLabel(
            card,
            text=icon,
            font=ctk.CTkFont(size=28),
            width=60
        ).pack(side="left", padx=20)
        
        # Info
        info_frame = ctk.CTkFrame(card, fg_color="transparent")
        info_frame.pack(side="left", fill="both", expand=True, padx=10)
        
        ctk.CTkLabel(
            info_frame,
            text=file['filename'],
            font=ctk.CTkFont(size=14, weight="bold"),
            anchor="w"
        ).pack(anchor="w")
        
        try:
            size = os.path.getsize(file['filepath']) if os.path.exists(file['filepath']) else 0
            size_formatted = self.format_file_size(size)
        except:
            size_formatted = "N/A"
        
        is_pdf = self.file_handler.is_pdf(file['filename'])
        type_text = f"{size_formatted} • {'🔒 PDF' if is_pdf else '💾 Téléchargeable'}"
        
        ctk.CTkLabel(
            info_frame,
            text=type_text,
            font=ctk.CTkFont(size=11),
            text_color=("gray50", "gray60"),
            anchor="w"
        ).pack(anchor="w")
        
        # Bouton sélectionner
        select_btn = ctk.CTkButton(
            card,
            text="✓ Sélectionner",
            width=130,
            height=40,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=("#1f538d", "#14375e"),
            hover_color=("#2563a8", "#1a4a7a"),
            command=lambda: self.select_file(file['id'], card)
        )
        select_btn.pack(side="right", padx=15)
        
        # Double-clic pour ouvrir
        card.bind('<Double-Button-1>', lambda e: self.open_file())
    
    def select_file(self, file_id: int, card: ctk.CTkFrame):
        """Sélectionner un fichier"""
        self.selected_file_id = file_id
        
        # Réinitialiser toutes les cartes
        for widget in self.files_list.winfo_children():
            if isinstance(widget, ctk.CTkFrame):
                widget.configure(border_color=("gray80", "gray30"), border_width=1)
        
        # Mettre en surbrillance la carte sélectionnée
        card.configure(border_color=("#1f538d", "#2563a8"), border_width=3)
    
    def add_files(self):
        """Ajouter des fichiers"""
        file_paths = filedialog.askopenfilenames(
            title="Sélectionner des fichiers",
            filetypes=[
                ("Tous supportés", "*.pdf *.docx *.xlsx *.doc *.xls"),
                ("PDF", "*.pdf"),
                ("Word", "*.docx *.doc"),
                ("Excel", "*.xlsx *.xls"),
                ("Tous", "*.*")
            ]
        )
        
        if not file_paths:
            return
        
        try:
            success_count = 0
            error_count = 0
            
            for file_path in file_paths:
                filename = os.path.basename(file_path)
                
                if self.file_handler.is_allowed_file(filename):
                    success, dest_path = self.file_handler.save_file(
                        file_path,
                        filename,
                        self.folder['name']
                    )
                    
                    if success:
                        self.db.add_file(self.folder['id'], filename, dest_path)
                        success_count += 1
                    else:
                        error_count += 1
                else:
                    error_count += 1
            
            if error_count == 0:
                messagebox.showinfo(
                    "Succès",
                    f"✅ {success_count} fichier(s) ajouté(s)"
                )
            else:
                messagebox.showwarning(
                    "Attention",
                    f"✅ {success_count} ajouté(s)\n"
                    f"⚠️ {error_count} erreur(s)"
                )
            
            self.load_files()
            self.on_changes()
            
        except Exception as e:
            messagebox.showerror("Erreur", f"❌ Impossible d'ajouter:\n{e}")
    
    def delete_file(self):
        """Supprimer le fichier sélectionné"""
        if not self.selected_file_id:
            messagebox.showwarning("Attention", "⚠️ Veuillez sélectionner un fichier")
            return
        
        file = self.db.get_file(self.selected_file_id)
        if not file:
            messagebox.showerror("Erreur", "❌ Fichier introuvable")
            return
        
        response = messagebox.askyesno(
            "Confirmation",
            f"⚠️ Supprimer :\n\n{file['filename']} ?",
            icon='warning'
        )
        
        if response:
            try:
                self.db.delete_file(self.selected_file_id)
                messagebox.showinfo("Succès", "✅ Fichier supprimé")
                self.selected_file_id = None
                self.load_files()
                self.on_changes()
            except Exception as e:
                messagebox.showerror("Erreur", f"❌ Impossible de supprimer:\n{e}")
    
    def open_file(self):
        """Ouvrir le fichier sélectionné"""
        if not self.selected_file_id:
            messagebox.showwarning("Attention", "⚠️ Veuillez sélectionner un fichier")
            return
        
        file = self.db.get_file(self.selected_file_id)
        if not file:
            messagebox.showerror("Erreur", "❌ Fichier introuvable")
            return
        
        if not os.path.exists(file['filepath']):
            messagebox.showerror("Erreur", "❌ Le fichier n'existe pas")
            return
        
        success = self.file_handler.open_file(file['filepath'])
        if not success:
            messagebox.showerror("Erreur", "❌ Impossible d'ouvrir le fichier")
    
    @staticmethod
    def format_file_size(size: int) -> str:
        """Formater la taille d'un fichier"""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024.0:
                return f"{size:.1f} {unit}"
            size /= 1024.0
        return f"{size:.1f} TB"