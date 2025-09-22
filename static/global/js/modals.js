class ModalManager {
    constructor() {
        this.modalRoot = document.getElementById('modal-root');
        this.modalContainer = this.modalRoot.querySelector('.modal-container');
        this.modalOverlay = this.modalRoot.querySelector('.modal-overlay');
        this.isOpen = false;
        
        this.setupEventListeners();
    }
    
    setupEventListeners() {
        // Close modal on overlay click
        this.modalOverlay.addEventListener('click', () => {
            this.closeModal();
        });
        
        // Close modal on ESC key
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape' && this.isOpen) {
                this.closeModal();
            }
        });
    }
    
    openModal(content, options = {}) {
        if (this.isOpen) this.closeModal();
        
        this.modalContainer.innerHTML = content;
        this.modalRoot.classList.remove('hidden');
        
        // Animate entrance
        gsap.fromTo(this.modalContainer, 
            { opacity: 0, scale: 0.96, y: -20 },
            { opacity: 1, scale: 1, y: 0, duration: 0.3, ease: "back.out(1.7)" }
        );
        
        gsap.fromTo(this.modalOverlay,
            { opacity: 0 },
            { opacity: 1, duration: 0.3 }
        );
        
        this.isOpen = true;
        
        // Trap focus inside modal
        this.trapFocus();
    }
    
    closeModal() {
        // Animate exit
        gsap.to(this.modalContainer, {
            opacity: 0, scale: 0.96, y: 20, duration: 0.2, onComplete: () => {
                this.modalRoot.classList.add('hidden');
                this.modalContainer.innerHTML = '';
                this.isOpen = false;
            }
        });
        
        gsap.to(this.modalOverlay, {
            opacity: 0, duration: 0.2
        });
    }
    
    trapFocus() {
        // Get all focusable elements in modal
        const focusableElements = this.modalContainer.querySelectorAll(
            'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])'
        );
        
        if (focusableElements.length === 0) return;
        
        const firstElement = focusableElements[0];
        const lastElement = focusableElements[focusableElements.length - 1];
        
        firstElement.focus();
        
        // Trap tab key within modal
        this.modalContainer.addEventListener('keydown', (e) => {
            if (e.key !== 'Tab') return;
            
            if (e.shiftKey) {
                if (document.activeElement === firstElement) {
                    lastElement.focus();
                    e.preventDefault();
                }
            } else {
                if (document.activeElement === lastElement) {
                    firstElement.focus();
                    e.preventDefault();
                }
            }
        });
    }
    
    // Method to load modal content via AJAX
    loadModal(url, options = {}) {
        axios.get(url)
            .then(response => {
                this.openModal(response.data, options);
            })
            .catch(error => {
                console.error('Error loading modal:', error);
            });
    }
}

// Initialize modal manager
const modalManager = new ModalManager();

// Helper function to open modals from anywhere
function openModal(url, options = {}) {
    modalManager.loadModal(url, options);
}