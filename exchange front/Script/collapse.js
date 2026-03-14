document.addEventListener('DOMContentLoaded', function () {
    const valutas = document.querySelectorAll('.valuta');

    valutas.forEach(valuta => {
        valuta.addEventListener('click', function () {
            const collapsedDiv = valuta.nextElementSibling;
            collapsedDiv.classList.toggle('active');
        });
    });
});
