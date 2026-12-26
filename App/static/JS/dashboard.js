document.addEventListener('DOMContentLoaded', function () {
    const toggle = document.querySelector('.menu-toggle');
    const sidebar = document.querySelector('.sidebar');
    if (toggle && sidebar) {
        toggle.addEventListener('click', function () {
            sidebar.classList.toggle('open');
        });
    }

    const facilitySelect = document.querySelector('#facility_id');
    const address = document.querySelector('#hospital-address');
    if (facilitySelect && address) {
        facilitySelect.addEventListener('change', function () {
            const option = facilitySelect.options[facilitySelect.selectedIndex];
            address.textContent = option.dataset.address || 'Select a facility';
        });
    }

    const providerDataScript = document.querySelector('#provider-address-data');
    if (providerDataScript) {
        try {
            const providerData = JSON.parse(providerDataScript.textContent || '[]');
            const savedProviderNames = {};

            providerData.forEach(function (entry) {
                const providerKey = (entry.provider || '').trim();
                const addressText = (entry.address || '').trim();
                const nameText = (entry.name || '').trim();
                if (!providerKey || !addressText || !nameText) {
                    return;
                }
                if (!savedProviderNames[providerKey]) {
                    savedProviderNames[providerKey] = {};
                }
                savedProviderNames[providerKey][addressText.toLowerCase()] = nameText;
            });

            document.querySelectorAll('textarea[data-name-field], input[data-name-field]').forEach(function (addressField) {
                const nameFieldName = addressField.name.replace(/_address$/, '_name');
                if (!nameFieldName) {
                    return;
                }

                const form = addressField.closest('.facility-form') || document;
                const nameField = form.querySelector('[name="' + nameFieldName + '"]');
                if (!nameField) {
                    return;
                }

                const providerKey = nameFieldName.replace(/_name$/, '');
                const fillSavedName = function () {
                    const enteredAddress = (addressField.value || '').trim();
                    if (!enteredAddress) {
                        return;
                    }

                    const recommendedName = savedProviderNames[providerKey] && savedProviderNames[providerKey][enteredAddress.toLowerCase()];
                    if (recommendedName && (!nameField.value || nameField.value.trim() === '')) {
                        nameField.value = recommendedName;
                    }
                };

                addressField.addEventListener('change', fillSavedName);
                addressField.addEventListener('input', fillSavedName);
            });
        } catch (error) {
            console.warn('Unable to parse saved provider address recommendations.', error);
        }
    }

    function updateContractEndDate(form) {
        const startField = form.querySelector('[name$="contract_start_date"]');
        const endField = form.querySelector('[name$="contract_end_date"]');
        const radioEndField = form.querySelector('[name$="radio_lab_contract_end_date"]');
        const radioNameField = form.querySelector('[name$="radio_lab_name"]');
        if (!startField || !endField) {
            return;
        }

        const parts = startField.value.split('-').map(Number);
        if (parts.length !== 3 || !parts[0] || !parts[1] || !parts[2]) {
            endField.value = '';
            if (radioEndField) {
                radioEndField.value = '';
            }
            return;
        }

        const [year, month, day] = parts;
        function formattedEndDate(duration) {
            const endYear = year + duration;
            const endDay = Math.min(day, new Date(endYear, month, 0).getDate());
            const endDate = new Date(endYear, month - 1, endDay - 1);
            return [
                endDate.getFullYear(),
                String(endDate.getMonth() + 1).padStart(2, '0'),
                String(endDate.getDate()).padStart(2, '0')
            ].join('-');
        }

        endField.value = formattedEndDate(5);
        if (radioEndField) {
            radioEndField.value = radioNameField && radioNameField.value
                ? formattedEndDate(7)
                : '';
        }
    }

    document.querySelectorAll('.facility-form, .form-panel form, #contract-form').forEach(function (form) {
        updateContractEndDate(form);
        form.addEventListener('input', function (event) {
            if (event.target.matches('[name$="contract_start_date"], [name$="radio_lab_name"]')) {
                updateContractEndDate(form);
            }
        });
        form.addEventListener('change', function (event) {
            if (event.target.matches('[name$="contract_start_date"], [name$="radio_lab_name"]')) {
                updateContractEndDate(form);
            }
        });
    });

    const formset = document.querySelector('#facility-formset');
    const addFacility = document.querySelector('#add-facility');
    const facilityForms = document.querySelector('#facility-forms');
    const emptyFacilityForm = document.querySelector('#empty-facility-form');
    if (formset && addFacility && facilityForms && emptyFacilityForm) {
        formset.addEventListener('input', function (event) {
            if (!event.target.matches('[name$="contract_start_date"], [name$="radio_lab_name"]')) {
                return;
            }
            const facilityForm = event.target.closest('.facility-form');
            if (facilityForm) {
                updateContractEndDate(facilityForm);
            }
        });
        formset.addEventListener('change', function (event) {
            if (!event.target.matches('[name$="contract_start_date"], [name$="radio_lab_name"]')) {
                return;
            }
            const facilityForm = event.target.closest('.facility-form');
            if (facilityForm) {
                updateContractEndDate(facilityForm);
            }
        });

        addFacility.addEventListener('click', function () {
            const totalForms = formset.querySelector('[name$="-TOTAL_FORMS"]');
            const formIndex = Number(totalForms.value);
            const newForm = emptyFacilityForm.innerHTML.replace(/__prefix__/g, formIndex);
            facilityForms.insertAdjacentHTML('beforeend', newForm);
            totalForms.value = formIndex + 1;
            const addedForm = facilityForms.lastElementChild;
            addedForm.querySelector('.facility-number').textContent = formIndex + 1;
            updateContractEndDate(addedForm);
        });

        formset.addEventListener('click', function (event) {
            if (!event.target.classList.contains('remove-facility')) {
                return;
            }
            const facilityForm = event.target.closest('.facility-form');
            const deleteField = facilityForm.querySelector('input[name$="-DELETE"]');
            if (deleteField) {
                deleteField.checked = true;
                facilityForm.hidden = true;
            }
        });
    }
});

function confirmDelete() {
    return window.confirm('Are you sure you want to delete this facility?\n\nThis action cannot be undone.');
}
