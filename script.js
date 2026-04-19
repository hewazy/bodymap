function showForm(){

    document.getElementById("home").style.display="none";

    document.getElementById("form").style.display="block";

}

function calculate(){

    let name = document.getElementById("name").value;

    let age = parseInt(document.getElementById("age").value);

    let height = parseFloat(document.getElementById("height").value);

    let weight = parseFloat(document.getElementById("weight").value);

    let goal = document.getElementById("goal").value;

    // VALIDATION

    if(!name || !age || !height || !weight){

        alert("Please fill all fields");

        return;

    }

    // BMR (Mifflin-St Jeor)

    let bmr = 10*weight + 6.25*height - 5*age + 5;

    let calories;

    if(goal=="lose") calories = bmr - 500;

    else if(goal=="gain") calories = bmr + 500;

    else calories = bmr;

    // MACROS

    let protein = weight * 2;

    let fat = weight * 0.8;

    let carbs = (calories - (protein*4 + fat*9)) / 4;

    // WORKOUT

    let workout;

    if(goal=="lose") workout = "Full Body + Cardio (5 days/week)";

    else if(goal=="gain") workout = "Push Pull Legs (6 days/week)";

    else workout = "Balanced Training (4 days/week)";

    document.getElementById("result").innerHTML = `

        <h3>Welcome ${name}</h3>

        🔥 Calories: ${Math.round(calories)} kcal<br>

        🥩 Protein: ${Math.round(protein)} g<br>

        🍞 Carbs: ${Math.round(carbs)} g<br>

        🥑 Fat: ${Math.round(fat)} g<br><br>

        🏋️ Workout: ${workout}

    `;

}